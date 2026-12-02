# 09. 셸 스크립트 · 자동화 — 같은 일을 두 번 손으로 하지 않기

> 솔루션 엔지니어는 수십 대 서버에 같은 점검·설치·수집을 반복한다.
> **안전하고 재실행 가능한(idempotent) 스크립트**를 쓰는 능력이 생산성과 사고율을 가른다.

## 학습 목표
- 실무에서 쓸 만한 bash 스크립트를 작성한다 (옵션 처리, 에러 처리, 종료 코드, 로그).
- cron 과 systemd timer 로 작업을 예약하고, 예약 작업의 함정을 피한다.
- logrotate 로 로그 관리를 자동화한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 1절 스크립트 뼈대를 복사해 `/tmp/t.sh` 로 저장하고 실행해보자. `set -u` 상태에서 없는 변수를 써보면 어떻게 되는지 확인.
- 2절 표의 "함정" 열을 하나씩 직접 재현해보자 (예: 공백 있는 파일명에 따옴표 없이 `rm $f`).
- 5절 cron 형식, 6절 logrotate 설정은 자주 쓰인다.

---

## 1. 스크립트 뼈대
```bash
#!/usr/bin/env bash
set -euo pipefail          # e: 실패 시 중단 / u: 미정의 변수 에러 / pipefail: 파이프 중간 실패 감지
IFS=$'\n\t'                 # (선택) 공백 포함 파일명 안전

readonly LOG=/var/log/myjob.log
log() { echo "$(date '+%F %T') [$$] $*" | tee -a "$LOG" >&2; }
die() { log "ERROR: $*"; exit 1; }
cleanup() { rm -rf "$TMPDIR"; }

TMPDIR=$(mktemp -d)
trap cleanup EXIT           # 어떤 식으로 끝나도 정리

[[ $EUID -eq 0 ]] || die "root 로 실행하세요"
command -v rsync >/dev/null || die "rsync 필요"

main() {
    log "start"
    # ...
    log "done"
}
main "$@"
```

## 2. 꼭 알아야 할 문법

| 주제 | 예 | 함정 |
|---|---|---|
| 따옴표 | `"$var"` | 따옴표 없으면 공백·`*` 에서 깨짐. **변수는 항상 따옴표** |
| 조건 | `[[ -f $f ]]`, `[[ $a == b* ]]`, `(( n > 3 ))` | `[ ]` 보다 `[[ ]]` 가 안전 |
| 파일 테스트 | `-f` 파일 `-d` 디렉터리 `-e` 존재 `-s` 비어있지 않음 `-x` 실행가능 | |
| 문자열 | `${var:-기본값}`, `${var#접두}`, `${var%접미}`, `${var//a/b}` | |
| 명령 결과 | `out=$(cmd)`, `if cmd; then` | `if [ $(cmd) ]` 같은 우회 불필요 |
| 반복 | `for f in /var/log/*.log; do`, `while read -r line; do ... done < file` | `for f in $(ls)` 금지 |
| 배열 | `arr=(a b c); "${arr[@]}"; ${#arr[@]}` | |
| 옵션 | `getopts "d:v" opt` | |
| 종료 코드 | `$?`, `exit 0/1/2` | 0 = 성공 |
| here-doc | `cat <<'EOF' > file` | `'EOF'` 면 변수 치환 안 됨 |

> 🔧 `shellcheck script.sh` — 위 함정의 대부분을 자동으로 잡아준다. 습관화하자.

## 3. Idempotent (몇 번 실행해도 같은 결과)
```bash
mkdir -p /opt/app                                  # 이미 있어도 OK
id app &>/dev/null || useradd -r app               # 없을 때만
grep -q '^vm.swappiness' /etc/sysctl.conf || echo 'vm.swappiness=10' >> /etc/sysctl.conf
ln -sfn /opt/app-1.2 /opt/app-current              # 링크 교체
```
설치/설정 스크립트가 중간에 실패해도 **다시 돌리면 되는** 구조가 운영의 기본이다.

## 4. 여러 서버에 실행
```bash
for h in web1 web2 web3; do
    echo "== $h"; ssh -o ConnectTimeout=5 "$h" 'uptime; df -h /' 
done
ssh host 'bash -s' < local_script.sh            # 로컬 스크립트를 원격 실행
parallel-ssh / pssh / ansible all -m shell -a 'uptime'   # 대규모라면
```
> 서버가 10대를 넘으면 Ansible 같은 구성관리 도구를 고려하자. 다만 **고객 환경엔 도구가 없을 수 있으므로** 순수 bash + ssh 로 해내는 능력이 기본기이다.

## 5. 예약 작업
### cron
```
# ┌ 분(0-59) ┌ 시(0-23) ┌ 일(1-31) ┌ 월(1-12) ┌ 요일(0-7, 0/7=일)
  */5         *          *          *          *     /opt/job.sh >> /var/log/job.log 2>&1
  0           3          *          *          1-5   /opt/backup.sh
```
```bash
crontab -e / crontab -l / crontab -l -u alice   # 사용자 크론
ls /etc/cron.d/ /etc/cron.{hourly,daily,weekly}  # 시스템 크론 (cron.d 는 사용자 필드 있음)
journalctl -u cron                               # 실행 이력 (RHEL: crond, /var/log/cron)
```
### systemd timer → 07-systemd-logs 6절

## 6. logrotate
```
/var/log/myapp/*.log {
    daily               # weekly / monthly / size 100M
    rotate 14           # 보관 개수
    compress
    delaycompress
    missingok
    notifempty
    create 0640 app app # 새 파일 권한 (copytruncate 와 함께 쓰지 않음)
    postrotate
        systemctl reload myapp >/dev/null 2>&1 || true
    endscript
}
```
```bash
logrotate -d /etc/logrotate.d/myapp   # 드라이런
logrotate -f /etc/logrotate.d/myapp   # 강제
cat /var/lib/logrotate/status         # 마지막 처리 시각
```


---

## ✅ 자가 점검
- [ ] `set -e` 가 있어도 실패를 못 잡는 경우는? (파이프, `if` 조건, `&&` 체인)
- [ ] `for f in $(ls *.log)` 가 왜 위험한가?
- [ ] 크론 작업이 "손으로 돌리면 되는데 크론에선 안 될 때" 의심 1순위 2가지는?
- [ ] logrotate `copytruncate` 의 위험은?
