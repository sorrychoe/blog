# 01. 리눅스 기본기 — 파일시스템 · 권한 · 텍스트 처리

> 트러블슈팅의 90% 는 "**어디에 무엇이 있는지 알고**, **필요한 줄만 뽑아내는**" 능력이다.
> 이 모듈은 이후 모든 모듈의 기초 체력이다.

## 학습 목표
- 리눅스 디렉터리 구조(FHS)를 보고 "로그는 어디, 설정은 어디, 런타임 정보는 어디" 를 바로 떠올린다.
- 권한 문제(`Permission denied`)를 rwx / 소유자 / 특수 권한 / ACL 관점에서 분석하고 해결한다.
- `grep`, `awk`, `sort`, `uniq`, `sed` 파이프라인으로 수만 줄의 로그에서 답을 뽑는다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**
1~5절을 읽으면서 코드 블록을 **직접 실행**해 보자. 특히:

- 1절: `cat /proc/loadavg`, `ls -l /proc/self/fd` 를 쳐보고 "파일처럼 읽힌다" 는 걸 확인
- 3절: 파일 하나 만들고 `chmod 750`, `chmod g+s`, `chmod +t` 를 바꿔가며 `ls -l` 변화 관찰
- 5절: "Top N 패턴" 5줄을 외울 때까지 반복

---

## 1. 디렉터리 구조 (FHS) — "어디를 봐야 하나"

| 경로 | 내용 | 트러블슈팅에서 |
|---|---|---|
| `/etc` | 설정 파일 | 서비스 설정, `fstab`, `hosts`, `resolv.conf`, `sudoers` |
| `/var/log` | 로그 | `syslog`, `auth.log`, `nginx/`, 애플리케이션 로그 |
| `/var/lib` | 서비스 상태 데이터 | DB 파일, 패키지 DB, docker 이미지 |
| `/tmp`, `/var/tmp` | 임시 파일 | 디스크 가득 참의 단골 범인, 악성코드 은신처 |
| `/proc` | 커널이 보여주는 **프로세스/시스템 실시간 정보** (가상 FS) | `/proc/<pid>/`, `/proc/meminfo`, `/proc/loadavg` |
| `/sys` | 장치·커널 파라미터 (가상 FS) | cgroup(`/sys/fs/cgroup`), 블록 장치 정보 |
| `/dev` | 장치 파일 | `/dev/sda`, `/dev/null`, `/dev/shm` |
| `/run` | 런타임 파일 (재부팅 시 사라짐) | PID 파일, 소켓 |
| `/opt`, `/usr/local` | 직접 설치한 소프트웨어 | 솔루션 제품 설치 위치로 자주 쓰임 |
| `/home`, `/root` | 사용자 홈 | `~/.ssh`, `~/.bashrc` |

> 💡 "모든 것은 파일이다" — 프로세스 정보(`/proc`), 장치(`/dev`), 커널 설정(`/proc/sys`)까지 **파일처럼 `cat` 할 수 있다**는 것이 리눅스 진단의 핵심이다.

```bash
cat /proc/loadavg          # 부하
cat /proc/meminfo | head   # 메모리
cat /proc/sys/vm/swappiness
ls -l /proc/self/fd        # 현재 셸이 연 파일들
```

## 2. 파일 다루기 필수 명령

| 목적 | 명령 |
|---|---|
| 정보 | `ls -alh`, `stat file`, `file file`, `tree -L 2` |
| 찾기 | `find /var/log -name "*.log" -mtime -1 -size +10M`, `locate`, `which`, `type` |
| 보기 | `cat`, `less` (`/검색`, `G` 끝, `F` 실시간), `head -n 20`, `tail -n 100 -f` |
| 링크 | 하드링크 `ln a b` (같은 inode), 심볼릭 `ln -s target link` |
| 압축 | `tar czf a.tgz dir/`, `tar xzf a.tgz -C /dest`, `tar tzf a.tgz`(목록), `gzip`/`zcat`/`zgrep` |
| 비교 | `diff -u a b`, `cmp`, `md5sum`/`sha256sum` |

**inode**: 파일의 메타데이터(권한, 소유자, 크기, 데이터 위치)를 담은 구조체. 파일 이름은 디렉터리가 가진 "이름 → inode 번호" 매핑일 뿐이다.
→ 그래서 *파일을 지워도(rm = 이름 삭제) 누군가 열고 있으면 공간이 반환되지 않는다* (05장에서 자세히).

## 3. 권한 — `Permission denied` 를 해부하기

```
-rwxr-x---  1 alice devteam  1024  deploy.sh
│└┬┘└┬┘└┬┘     └─┬─┘ └──┬──┘
│ │  │  │        │      └ 그룹
│ │  │  │        └ 소유자
│ │  │  └ other  : ---  (0)
│ │  └ group     : r-x  (5)
│ └ user(owner)  : rwx  (7)    → 750
└ 파일 종류 (- 파일, d 디렉터리, l 링크, s 소켓, b/c 장치)
```

| 권한 | 파일 | 디렉터리 |
|---|---|---|
| r (4) | 내용 읽기 | 목록 보기(`ls`) |
| w (2) | 내용 수정 | 안에 파일 **생성/삭제/이름변경** (파일 자체 권한과 무관!) |
| x (1) | 실행 | **진입(`cd`)·경로 통과** — x 없으면 하위 파일 접근 불가 |

> ⚠️ 흔한 함정: `/a/b/c/file` 을 읽으려면 `/a`, `/a/b`, `/a/b/c` **모두에 x 권한**이 필요하다.
> `namei -l /a/b/c/file` 로 경로 전체 권한을 한 번에 확인하자.

### 특수 권한

| 이름 | 표기 | 의미 | 예 |
|---|---|---|---|
| SUID | `rws------` (4000) | 실행 시 **파일 소유자 권한**으로 실행 | `/usr/bin/passwd` — 보안 감사 대상 |
| SGID (디렉터리) | `rwxrws---` (2000) | 안에서 만든 파일이 **디렉터리의 그룹**을 상속 | 팀 공유 디렉터리 |
| Sticky | `rwxrwxrwt` (1000) | 쓰기 가능해도 **자기 파일만 삭제** 가능 | `/tmp` |

### umask 와 ACL
- `umask 022` → 새 파일 644, 새 디렉터리 755. `umask 002` → 664 / 775 (그룹 쓰기 허용)
- ACL: rwx 3단계로 표현 못하는 권한. `setfacl -m u:bob:rw file`, `getfacl file`
- **기본(default) ACL**: `setfacl -d -m g:devteam:rwx dir` → 디렉터리 안에 새로 생기는 파일에 자동 적용

```bash
chmod 750 file ; chmod g+w,o-rwx file ; chmod -R u=rwX,g=rX dir   # 대문자 X: 디렉터리에만 x
chown alice:devteam file ; chgrp devteam file
id alice ; groups alice ; getent group devteam
```

## 4. 스트림과 파이프

```
            ┌──────────┐ stdout(1) ─▶ 화면 / 파일 / 다음 명령
 stdin(0) ─▶│ 프로세스 │
            └──────────┘ stderr(2) ─▶ 화면
```

| 표현 | 의미 |
|---|---|
| `cmd > f` / `>> f` | stdout 덮어쓰기 / 추가 |
| `cmd 2> err.log` | stderr 만 |
| `cmd > all.log 2>&1` | 둘 다 (순서 중요! `2>&1 > f` 는 다르게 동작) |
| `cmd &> /dev/null` | 전부 버림 |
| `cmd1 \| cmd2` | cmd1 의 stdout → cmd2 의 stdin |
| `cmd \| tee f` | 화면에도 보고 파일에도 저장 |
| `cmd <<'EOF' ... EOF` | here-document (여러 줄 입력) |
| `$(cmd)` | 명령 결과를 값으로 |
| `xargs` | stdin 을 인자로 변환 `find . -name "*.tmp" \| xargs rm` |

## 5. 텍스트 처리 — 로그 분석의 무기

| 도구 | 한 줄 요약 | 예 |
|---|---|---|
| `grep` | 줄 필터 | `grep -i error`, `-v`(제외), `-c`(개수), `-E 'a\|b'`, `-o`(매칭 부분만), `-r`(재귀), `-A3 -B3`(앞뒤 줄) |
| `cut` | 구분자로 열 자르기 | `cut -d: -f1 /etc/passwd` |
| `awk` | 열 단위 처리 + 계산 | `awk '$9>=500 {print $1}'`, `awk '{s+=$NF} END {print s/NR}'` |
| `sort` | 정렬 | `-n`(숫자), `-r`(역순), `-k2`(2번째 열), `-h`(1K 2M) |
| `uniq` | 연속 중복 제거 (**sort 먼저!**) | `uniq -c` 개수 세기 |
| `sed` | 치환/편집 | `sed 's/foo/bar/g'`, `sed -n '10,20p'`, `sed -i.bak '/^#/d' conf` |
| `wc` | 세기 | `wc -l` |
| `head`/`tail` | 앞/뒤 | `tail -f`, `tail -F`(로테이트돼도 추적) |
| `column -t` | 표 정렬 | |

### 🔥 반드시 손에 익혀야 할 패턴: "Top N"
```bash
# 접속 IP Top 10
awk '{print $1}' access.log | sort | uniq -c | sort -rn | head
# 상태코드 분포
awk '{print $9}' access.log | sort | uniq -c | sort -rn
# 분 단위 에러 추이
grep ' 500 ' access.log | awk '{print substr($4, 14, 5)}' | uniq -c
# 평균 응답시간 (마지막 필드)
awk '{sum+=$NF; n++} END {printf "%.3f\n", sum/n}' access.log
# 그룹별 평균
awk '{s[$7]+=$NF; c[$7]++} END {for (k in s) printf "%.3f %s\n", s[k]/c[k], k}' access.log | sort -rn | head
```

## 6. 도움말 찾기
- `man ls`, `man 5 passwd`(설정 파일 형식), `man -k keyword`
- `cmd --help`
- man 페이지가 없는 경량 환경에서는 [man7.org](https://man7.org/linux/man-pages/) 를 이용하자.


---

## ✅ 자가 점검
- [ ] `/var/log`, `/proc`, `/etc` 각각에서 확인할 수 있는 것 3가지씩 말할 수 있다
- [ ] 디렉터리에 `w` 는 있는데 `x` 가 없으면 무슨 일이 생기는지 설명할 수 있다
- [ ] `2>&1 > file` 과 `> file 2>&1` 의 차이를 설명할 수 있다
- [ ] 로그 파일에서 "분 단위 5xx 발생 건수" 를 한 줄 명령으로 뽑을 수 있다
