# 08. 계정 · 권한 · SSH 보안 — "접속이 안 돼요", "권한을 최소로 주세요"

> 고객사 서버는 보안 정책이 엄격하다. root 직접 로그인 금지, 비밀번호 로그인 금지, sudo 는 필요한 명령만.
> 이 안에서 일하려면 **계정·sudo·SSH 를 정확히 이해**해야 한다.

## 학습 목표
- 사용자/그룹 관리와 관련 파일(`/etc/passwd`, `/etc/shadow`, `/etc/group`)을 이해한다.
- SSH 키 인증의 동작 원리와 실패 원인(권한, 소유권, 설정)을 진단한다.
- sudoers 로 **최소 권한**을 설계한다.
- 기본 보안 점검 항목(열린 포트, SUID, 로그인 이력, 방화벽)을 확인한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 1절: `id`, `getent passwd root`, `getent group sudo` 로 계정 구조 확인.
- 2절 StrictModes 권한표를 외워두자.
- 3절 sudoers 문법과 "셸 탈출 가능한 프로그램" 경고를 꼭 읽자.

---

## 1. 사용자와 그룹
```bash
id alice ; groups alice
getent passwd alice          # name:x:UID:GID:comment:home:shell
getent group devteam
useradd -m -s /bin/bash alice          # 일반 사용자
useradd -r -s /usr/sbin/nologin svc    # 서비스(시스템) 계정
usermod -aG docker alice               # 보조 그룹 추가 (-a 빠뜨리면 기존 그룹이 사라짐!)
passwd -l alice ; passwd -S alice      # 잠금 / 상태
chage -l alice                         # 비밀번호 만료 정책
userdel -r alice
```

| 파일 | 내용 |
|---|---|
| `/etc/passwd` | 계정 목록 (누구나 읽기 가능) |
| `/etc/shadow` | 비밀번호 해시, 만료 정보 (root 만) |
| `/etc/group` | 그룹 |
| `/etc/login.defs` | UID 범위, 기본 umask 등 |

> 그룹 변경은 **다시 로그인해야** 반영된다 (`newgrp` 또는 재접속). "그룹 넣었는데 권한이 없어요" 의 단골 원인.

## 2. SSH
### 키 인증 흐름
```
클라이언트 (~/.ssh/id_ed25519 개인키)  ──▶  서버 (~/.ssh/authorized_keys 에 공개키)
  서버가 챌린지 → 클라이언트가 개인키로 서명 → 서버가 공개키로 검증
```
```bash
ssh-keygen -t ed25519 -C "me@laptop"
ssh-copy-id user@host
ssh -v user@host            # 🔥 접속 문제는 -v (최대 -vvv) 부터
ssh -i key -o IdentitiesOnly=yes user@host
```

### StrictModes — 권한이 느슨하면 키를 거부

| 경로 | 권장 권한 | 소유자 |
|---|---|---|
| 홈 디렉터리 | 755 이하 (그룹/기타 쓰기 금지) | 본인 |
| `~/.ssh` | 700 | 본인 |
| `~/.ssh/authorized_keys` | 600 | 본인 |
| 개인키 | 600 | 본인 (느슨하면 **클라이언트**가 거부: `UNPROTECTED PRIVATE KEY FILE`) |

서버 로그(`journalctl -u ssh`, `/var/log/auth.log`, RHEL `/var/log/secure`)에 `Authentication refused: bad ownership or modes` 처럼 원인이 찍힌다.

### sshd 하드닝 (`/etc/ssh/sshd_config` 또는 `/etc/ssh/sshd_config.d/*.conf`)
```
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AllowUsers deploy ops
MaxAuthTries 3
```
```bash
sshd -t                     # 문법 검사 (🔥 재시작 전 필수)
sshd -T | grep -i passwordauth   # 실제 적용값
systemctl reload ssh
```
> ⚠️ 원격에서 sshd 설정을 바꿀 때는 **기존 세션을 하나 열어둔 채로** 새 세션 접속을 테스트하자. 잘못되면 서버에서 쫓겨난다.

## 3. sudo — 최소 권한
```bash
visudo                              # 🔥 반드시 visudo 로 (문법 검사)
visudo -f /etc/sudoers.d/operator   # 파일 분리 권장
visudo -c                           # 전체 문법 검사
sudo -l -U operator                 # 그 사용자가 할 수 있는 것
```
```
# 사용자  호스트=(실행계정)  옵션: 명령(절대경로, 인자까지)
operator  ALL=(root) NOPASSWD: /usr/bin/systemctl restart nginx, /usr/bin/journalctl -u nginx *
%devteam  ALL=(ALL) ALL
```

- 명령은 **절대경로**, 가능하면 **인자까지** 지정.
- `vi`, `less`, `find`, `tar`, `python` 처럼 **다른 명령을 실행할 수 있는 프로그램**을 sudo 로 허용하면 사실상 root 를 준 것과 같다 (셸 탈출 가능).
- sudo 사용 이력: `journalctl _COMM=sudo`, `/var/log/auth.log`.

## 4. 기본 보안 점검 항목
```bash
ss -tulnp                                 # 불필요하게 열린 포트
last -n 20 ; lastb -n 20                  # 로그인 / 실패 이력
who ; w                                   # 현재 접속자
awk -F: '$3 == 0' /etc/passwd             # UID 0 계정은 root 하나여야 함
find / -xdev -perm -4000 -type f 2>/dev/null   # SUID 파일 목록 (기준선과 비교)
crontab -l ; ls /etc/cron.*               # 예약 작업 확인
systemctl list-unit-files --state=enabled # 자동 시작 서비스
```
> 💡 보안 점검은 **기준선(baseline)** 과의 비교가 핵심이다. 정상 상태의 목록을 저장해두면 변화를 바로 찾을 수 있다.
> 침해가 의심되면 스스로 정리하기보다 **고객사 보안팀/침해대응 절차**에 따라 증거를 보존하고 에스컬레이션하는 것이 원칙이다.

## 5. 방화벽과 SELinux/AppArmor (개요)
- 방화벽: 06-network 8절 참고. 필요한 포트만 허용(default deny).
- **SELinux** (RHEL 계열): 권한이 맞는데도 `Permission denied` → `getenforce`, `ausearch -m avc -ts recent`, `ls -Z`. 끄지 말고 정책/라벨을 맞추는 것이 정답 (`restorecon`, `semanage port`).
- **AppArmor** (Ubuntu): `aa-status`, `dmesg | grep apparmor`.


---

## ✅ 자가 점검
- [ ] `usermod -G docker alice` 와 `usermod -aG docker alice` 의 차이는?
- [ ] SSH 키 로그인이 안 될 때 서버 쪽에서 볼 로그와 확인할 권한 3곳은?
- [ ] sudo 로 `vim` 을 허용하면 왜 위험한가?
- [ ] 원격에서 sshd 설정을 바꿀 때의 안전 수칙은?
