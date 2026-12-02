# 02. 프로세스 — 서버에서 "무엇이" 돌고 있는가

> 모든 장애는 결국 **어떤 프로세스**가 무언가를 너무 많이 쓰거나, 멈췄거나, 죽은 것이다.
> 프로세스를 찾고, 해부하고, 올바르게 멈추는 법을 익힌다.

## 학습 목표
- `ps`, `top`, `pstree`, `/proc` 로 프로세스의 정체(실행 파일, 열린 파일, 포트, 환경변수, 부모)를 밝힌다.
- 프로세스 상태(R/S/D/Z/T)와 좀비·고아 프로세스를 설명하고 처리한다.
- 시그널을 이해하고, `kill -9` 를 왜 마지막 수단으로 써야 하는지 설명한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 2절 상태표(R/S/D/Z/T)와 3절 `ps -eo ...` 형식을 직접 쳐보자.
- 4절 `/proc/<PID>` 표는 **내 셸(`$$`)을 대상으로** 하나씩 열어보자: `ls -l /proc/$$/cwd`, `tr '\0' '\n' < /proc/$$/environ | head`
- 5절 시그널 표는 워밍업에서 직접 보내본다.

---

## 1. 프로세스의 탄생: fork → exec

```
bash (PID 100)
  │ fork()           ← 자기 자신을 복제 (PID 200 생성, 부모는 100)
  ▼
bash (PID 200) ──exec("/usr/bin/ls")──▶ ls (PID 200)   ← 같은 PID 로 프로그램만 교체
  │ exit(0)
  ▼
부모(100)가 wait() 로 종료 상태를 회수해야 PID 200 이 완전히 사라짐
```

- **PID 1** (systemd/init): 모든 프로세스의 조상. 부모가 먼저 죽은 **고아(orphan)** 를 입양해 회수(reap)한다.
- **스레드**: 같은 프로세스 안에서 메모리를 공유하는 실행 흐름. 리눅스에서는 스레드도 각자 TID 를 가진 "태스크".

## 2. 프로세스 상태 (`ps` 의 STAT 열)

| 상태 | 의미 | 주의 |
|---|---|---|
| `R` | Running / 실행 대기(run queue) | load average 에 포함 |
| `S` | Interruptible sleep (이벤트 대기) | 대부분 프로세스는 S |
| `D` | **Uninterruptible sleep** (주로 디스크/NFS I/O 대기) | `kill -9` 도 안 먹음. load average 에 포함! |
| `Z` | **Zombie** — 종료됐지만 부모가 회수 안 함 | 자원은 없지만 PID 를 점유 |
| `T` | Stopped (SIGSTOP, Ctrl+Z, 디버거) | |
| `I` | Idle 커널 스레드 | |

추가 문자: `s` 세션 리더, `+` 포그라운드, `l` 멀티스레드, `<` 높은 우선순위, `N` 낮은 우선순위

## 3. 프로세스 조회 명령

```bash
ps aux                                   # BSD 스타일 — %CPU, %MEM, RSS 한눈에
ps -ef                                   # System V 스타일 — PPID 확인
ps -eo pid,ppid,user,stat,%cpu,%mem,etime,cmd --sort=-%cpu | head   # 🔥 원하는 열만
ps -o pid,lstart,etime,cmd -p 1234       # 시작 시각, 실행 기간
ps -eLf                                  # 스레드까지
pstree -pa                               # 트리 + PID + 인자
pgrep -af nginx                          # 이름으로 PID 찾기
top / htop                               # 실시간
```

### top 필수 단축키

| 키 | 기능 |
|---|---|
| `1` | CPU 코어별 보기 |
| `P` / `M` / `T` | CPU / 메모리 / 시간 순 정렬 |
| `c` | 전체 명령줄 보기 |
| `H` | 스레드 단위 보기 |
| `k` | kill, `r` renice |
| `f` | 표시 열 선택 (PPID, nTH 등 추가) |
| `-p PID` | `top -p 1234` 특정 프로세스만 |
| batch | `top -b -n 1 > snapshot.txt` (장애 시점 스냅샷 저장) |

## 4. `/proc/<PID>` — 프로세스 해부학 🔬

| 파일 | 내용 | 실전 용도 |
|---|---|---|
| `cmdline` | 실행 인자 (`\0` 구분) | `tr '\0' ' ' < /proc/PID/cmdline` |
| `exe` | 실제 실행 파일 링크 | 이름 위장한 프로세스의 **진짜 정체** |
| `cwd` | 작업 디렉터리 | 상대 경로로 파일을 쓰는 프로그램 추적 |
| `environ` | 시작 시 환경변수 | `tr '\0' '\n' < /proc/PID/environ` |
| `fd/` | 열린 파일·소켓 | `ls -l /proc/PID/fd` |
| `status` | 상태, 메모리(VmRSS), 스레드 수, UID | |
| `limits` | ulimit (Max open files 등) | "Too many open files" 진단 |
| `cgroup` | 소속 cgroup (= 어떤 서비스/컨테이너인가) | |
| `stack`, `wchan` | 커널에서 어디서 대기 중인지 | D 상태 진단 |
| `io` | 읽고 쓴 바이트 | 디스크 I/O 범인 찾기 |
| `task/` | 스레드 목록 | |

```bash
lsof -p PID          # 열린 파일 전부
lsof -i :8080        # 이 포트를 쓰는 프로세스
ss -tlnp             # 리스닝 포트 + 프로세스
```

## 5. 시그널

| 번호 | 이름 | 기본 동작 | 용도 |
|---|---|---|---|
| 1 | `SIGHUP` | 종료 | 관례적으로 **설정 재적재(reload)** (nginx, sshd) |
| 2 | `SIGINT` | 종료 | Ctrl+C |
| 9 | `SIGKILL` | 강제 종료 | **잡을 수 없음**. 정리 작업 없이 즉사 |
| 15 | `SIGTERM` | 종료 | `kill` 기본값. **정상 종료 요청** — 프로그램이 정리 후 종료 |
| 17 | `SIGCHLD` | 무시 | 자식 종료 알림 → 부모가 wait() 할 타이밍 |
| 18/19 | `SIGCONT`/`SIGSTOP` | 재개/정지 | STOP 은 잡을 수 없음 |
| 10/12 | `SIGUSR1/2` | 종료 | 앱 정의 (예: 로그 레벨 변경, 덤프) |

```bash
kill -l                 # 목록
kill PID                # = kill -15
kill -HUP $(pidof nginx)
pkill -f "python app.py"
killall -s TERM myapp
```

### 왜 `kill -9` 는 마지막 수단인가
SIGKILL 은 프로세스에게 아무 기회도 주지 않는다.

- 버퍼에 있던 데이터 유실, 트랜잭션 중단
- **lock 파일·PID 파일·임시 파일이 남아** 재시작이 실패 ("already running")
- 자식 프로세스가 고아로 남음, 공유 메모리·세마포어 누수

👉 순서: `kill -TERM` → 몇 초 대기 → 그래도 안 죽으면 `kill -KILL`. (systemd 의 `TimeoutStopSec` 가 정확히 이 동작)

## 6. 좀비 vs 고아

| | 좀비 (Zombie) | 고아 (Orphan) |
|---|---|---|
| 정의 | 자식이 죽었는데 **부모가 회수 안 함** | 부모가 먼저 죽은 자식 |
| 상태 | `Z` / `<defunct>` | 정상 실행 중 (PPID 가 1 또는 subreaper 로 바뀜) |
| 문제 | 쌓이면 **PID 고갈** → fork 실패 | 대개 문제 없음 (init 이 입양) |
| 해결 | 좀비는 이미 죽어서 kill 불가 → **부모를 고치거나 부모를 종료** | — |

## 7. 작업 제어 & 백그라운드

```bash
long_job &               # 백그라운드 실행
jobs ; fg %1 ; bg %1     # Ctrl+Z 로 멈춘 뒤 bg 로 백그라운드 재개
nohup long_job > out.log 2>&1 &   # 터미널 끊겨도(SIGHUP) 계속
disown %1                # 이미 실행한 작업을 셸에서 분리
setsid cmd               # 새 세션으로 완전 분리
tmux / screen            # 🔥 원격 작업 필수 — SSH 끊겨도 작업 유지
```

## 8. 우선순위
- `nice -n 10 cmd` (−20 높음 ~ 19 낮음), `renice -n 5 -p PID`
- I/O 우선순위: `ionice -c3 -p PID` (idle 클래스)


---

## ✅ 자가 점검
- [ ] `ps` 에 나온 이름이 진짜 실행 파일이 아닐 수 있다. 진짜 정체를 확인하는 방법 2가지는?
- [ ] D 상태 프로세스가 `kill -9` 로 안 죽는 이유는?
- [ ] 좀비 프로세스 1000개가 쌓였다. 무엇을 해야 하나?
- [ ] SIGTERM 과 SIGKILL 의 차이, systemd 가 서비스를 멈추는 순서를 설명할 수 있다
