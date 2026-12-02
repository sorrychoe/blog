# 07. systemd · 서비스 · 로그 — "서비스가 안 올라와요"

> 현대 리눅스(RHEL 7+, Ubuntu 16.04+)에서 서비스는 **systemd** 가, 로그는 **journald** 가 관리한다.
> 솔루션을 설치·운영하면 결국 "내 제품을 systemd 서비스로 등록하고, 안 뜰 때 원인을 찾는" 일을 반복하게 된다.

## 학습 목표
- 부팅 과정과 systemd 의 역할을 설명한다.
- 유닛 파일을 읽고 쓰고, 실패한 서비스의 **진짜 원인**을 journal 에서 찾는다.
- `journalctl` 필터(유닛, 우선순위, 시간, 부팅)를 자유자재로 쓴다.
- cron 대신 systemd timer 를 작성한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 2절 유닛 파일 해부: `systemctl cat nginx`, `systemctl cat ssh` 로 실제 유닛을 열어 각 줄을 표와 대조해보자.
- 2절 **Exit status 표**는 자주 쓰인다.
- 4절 `journalctl` 필터를 하나씩 실행해보자 (`-u`, `-p`, `--since`, `-o json-pretty`).

---

## 1. 부팅 과정
```
전원 → BIOS/UEFI → 부트로더(GRUB2) → 커널 + initramfs → systemd (PID 1)
                                                         └▶ default.target (multi-user / graphical)
                                                              └▶ 의존성 순서대로 유닛 기동
```
```bash
systemctl get-default                 # multi-user.target
systemd-analyze                       # 부팅 소요 시간
systemd-analyze blame | head          # 느린 유닛
systemd-analyze critical-chain
journalctl -b -1 -p err               # "지난 부팅"의 에러 (재부팅 원인 조사)
last -x reboot shutdown | head        # 재부팅 이력
```
> 부팅이 안 되면: GRUB 에서 `systemd.unit=rescue.target` 또는 `emergency.target`, 클라우드는 **시리얼 콘솔**로 접근. 흔한 원인은 `/etc/fstab` 오류.

## 2. 유닛(Unit)

| 종류 | 예 | 역할 |
|---|---|---|
| `.service` | `nginx.service` | 데몬/프로세스 |
| `.timer` | `logrotate.timer` | 스케줄 실행 (cron 대체) |
| `.socket` | `ssh.socket` | 소켓 활성화 |
| `.target` | `multi-user.target` | 유닛 묶음 (runlevel 대체) |
| `.mount` | `data.mount` | 마운트 |

### 유닛 파일 위치 (우선순위 높은 순)

| 경로 | 용도 |
|---|---|
| `/etc/systemd/system/` | **관리자가 만든/수정한 유닛** ← 여기에 작성 |
| `/run/systemd/system/` | 런타임 |
| `/usr/lib/systemd/system/` (`/lib/...`) | 패키지가 설치한 유닛 — **직접 수정 금지** (업데이트 시 덮어씀) |

### 서비스 유닛 해부
```ini
[Unit]
Description=Order API
After=network-online.target postgresql.service   # 순서 (이것 다음에 시작)
Wants=network-online.target                      # 약한 의존 (같이 시작 시도)
Requires=postgresql.service                      # 강한 의존 (저게 실패하면 나도 실패)

[Service]
Type=simple                 # simple(기본) | forking(데몬화하는 구형) | oneshot(한 번 실행) | notify
User=orderapi
WorkingDirectory=/opt/order-api
EnvironmentFile=/etc/order-api/env     # '-' 접두어 붙이면 파일 없어도 OK: EnvironmentFile=-/etc/...
ExecStartPre=/opt/order-api/check-config
ExecStart=/opt/order-api/bin/server --port ${PORT}
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure          # no | on-failure | always
RestartSec=5
LimitNOFILE=65535           # ⚠️ limits.conf 는 systemd 서비스에 적용 안 됨
MemoryMax=2G
CPUQuota=200%

[Install]
WantedBy=multi-user.target  # enable 시 이 target 에 연결
```

### 실패 시 Exit status 해석

| status | 의미 |
|---|---|
| `203/EXEC` | ExecStart 실행 불가 (경로 오류, 실행 권한 없음, 잘못된 shebang) |
| `217/USER` | `User=` 의 사용자가 없음 |
| `200/CHDIR` | WorkingDirectory 없음 |
| `226/NAMESPACE` | 보안 옵션(ProtectSystem 등) 관련 디렉터리 문제 |
| `1`, `2` ... | 앱이 직접 반환한 종료 코드 → **앱 로그 확인** |
| `9/KILL` | SIGKILL (OOM 의심) |
| Result: `start-limit-hit` | 너무 자주 재시작 → systemd 가 포기 |

## 3. systemctl
```bash
systemctl status nginx              # 상태 + 최근 로그 10줄
systemctl start|stop|restart|reload nginx
systemctl enable --now nginx        # 부팅 시 자동 시작 + 지금 시작
systemctl disable|mask nginx        # mask = 아예 시작 불가
systemctl cat nginx                 # 실제 적용 중인 유닛 + drop-in
systemctl edit nginx                # drop-in 생성 (override.conf) — 원본을 건드리지 않고 수정
systemctl edit --full nginx         # 전체 복사본 편집
systemctl daemon-reload             # 🔥 유닛 파일 수정 후 필수
systemctl list-units --failed       # 실패한 유닛 목록
systemctl list-unit-files --state=enabled
systemctl show -p MainPID,NRestarts,ExecMainStatus nginx
systemctl reset-failed nginx        # 실패 상태/재시작 카운터 초기화
systemctl list-dependencies nginx
```

## 4. journalctl — 로그 검색
```bash
journalctl -u nginx                 # 유닛별
journalctl -u nginx -f              # 실시간 (tail -f)
journalctl -u nginx -n 50 --no-pager
journalctl -u nginx --since "10 min ago"
journalctl --since "2026-10-18 09:00" --until "2026-10-18 10:00"
journalctl -p err -b                # 이번 부팅의 err 이상 (emerg~err)
journalctl -k                       # 커널 메시지 (= dmesg)
journalctl -t sshd                  # SYSLOG_IDENTIFIER (태그)
journalctl _PID=1234                # 필드로 필터
journalctl -u nginx -o json-pretty  # 모든 필드 보기
journalctl -u nginx -o cat          # 메시지만
journalctl --disk-usage ; journalctl --vacuum-time=7d
```

### 우선순위 (syslog severity)

| 0 emerg | 1 alert | 2 crit | 3 err | 4 warning | 5 notice | 6 info | 7 debug |
|---|---|---|---|---|---|---|---|

`-p err` = 0~3 모두.

### journal 이 영구 저장되는가?
`/var/log/journal/` 디렉터리가 있으면 영구, 없으면 `/run/log/journal`(재부팅 시 사라짐). `/etc/systemd/journald.conf` 의 `Storage=persistent`.
> 재부팅 원인 조사를 해야 하는데 이전 부팅 로그가 없다? → 이 설정부터 확인.

## 5. 전통적인 로그 파일 (rsyslog)

| Ubuntu/Debian | RHEL/CentOS | 내용 |
|---|---|---|
| `/var/log/syslog` | `/var/log/messages` | 일반 시스템 로그 |
| `/var/log/auth.log` | `/var/log/secure` | 인증, sudo, ssh |
| `/var/log/kern.log` | (messages) | 커널 |
| `/var/log/dpkg.log`, `apt/` | `/var/log/dnf.log`, `yum.log` | 패키지 설치 이력 |
| `/var/log/<앱>/` | 동일 | nginx, mysql 등 |

```bash
logger -t myapp -p user.err "test error"   # 로그 직접 남기기 (스크립트에서 유용)
dmesg -T | tail                             # 커널 링 버퍼 (사람이 읽는 시간)
```

## 6. systemd timer (cron 대체)
```ini
# /etc/systemd/system/backup.timer
[Timer]
OnCalendar=*-*-* 03:00:00    # 매일 03시   (systemd-analyze calendar "..." 로 검증)
# OnUnitActiveSec=10min      # 마지막 실행 10분 후마다
Persistent=true              # 꺼져 있던 동안 놓친 실행을 부팅 후 수행
[Install]
WantedBy=timers.target
```
`backup.timer` 는 같은 이름의 `backup.service` 를 실행한다.
```bash
systemctl list-timers
systemctl enable --now backup.timer
```

| | cron | systemd timer |
|---|---|---|
| 로그 | 메일/직접 리다이렉트 | journal 에 자동 |
| 실패 감지 | 어려움 | `systemctl --failed`, `OnFailure=` |
| 중복 실행 방지 | 직접 구현 (flock) | 기본 (서비스가 실행 중이면 다시 안 띄움) |
| 자원 제한 | 없음 | CPUQuota, MemoryMax 등 |


---

## ✅ 자가 점검
- [ ] `/usr/lib/systemd/system/` 의 유닛을 직접 고치면 안 되는 이유와 대안은?
- [ ] 유닛 파일 수정 후 반영이 안 된다. 빠뜨린 명령은?
- [ ] `status=203/EXEC` 를 보면 무엇부터 확인하나?
- [ ] 어젯밤 서버가 재부팅됐다. 직전 로그를 어떻게 보나?
- [ ] cron 작업을 timer 로 바꾸면 얻는 이점 3가지는?
