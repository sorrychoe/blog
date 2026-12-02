# 03. CPU — "서버가 느려요", "CPU 100% 알람이 떴어요"

> CPU 문제는 가장 자주 받는 문의지만, **"CPU 사용률이 높다"와 "load 가 높다"는 다른 이야기**이다.
> 숫자 하나하나의 의미를 알아야 엉뚱한 범인을 잡지 않는다.

## 학습 목표
- `top` 첫 줄부터 다섯째 줄까지 모든 숫자의 의미를 설명한다.
- CPU 를 많이 쓰는 **프로세스 → 스레드 → 원인 코드** 순으로 좁혀 들어간다.
- load average 가 높은데 CPU 가 한가한 상황(D 상태)을 진단한다.
- 컨테이너/cgroup 의 CPU 제한(throttling)으로 인한 성능 저하를 찾는다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 2절 `top` 해부를 보면서 **실제 `top` 화면**의 각 숫자를 손가락으로 짚어가며 읽자. `1`, `P`, `M`, `H`, `c` 키를 눌러보자.
- 3절의 `stress-ng` 로 부하를 직접 만들고 `mpstat -P ALL 1`, `vmstat 1`, `pidstat -u 1` 에서 어떻게 보이는지 확인하자.
- 6절 진단 흐름도를 펼쳐두고 읽자.

---

## 1. CPU 정보
```bash
nproc                  # 논리 코어 수
lscpu                  # 소켓, 코어, 스레드(하이퍼스레딩), 모델, NUMA
cat /proc/cpuinfo | grep "model name" | uniq -c
```
> 논리 코어 수를 먼저 알아야 load average 와 `%CPU` 를 해석할 수 있다. 8코어 서버에서 `%CPU 400` 은 4코어를 꽉 쓰는 것이다.

## 2. `top` 완전 해부

```
top - 14:02:11 up 3 days,  2 users,  load average: 8.12, 4.03, 1.20   ← ①
Tasks: 213 total,   3 running, 210 sleeping,   0 stopped,   0 zombie
%Cpu(s): 72.1 us, 20.3 sy,  0.0 ni,  5.1 id,  1.8 wa,  0.0 hi,  0.7 si,  0.0 st  ← ②
MiB Mem :  7820.4 total,   312.5 free,  5120.1 used,  2387.8 buff/cache
MiB Swap:  2048.0 total,  2048.0 free,     0.0 used.  2410.2 avail Mem

    PID USER  PR  NI    VIRT    RES   SHR S  %CPU  %MEM     TIME+ COMMAND      ← ③
   4211 app   20   0 3.2g    1.1g  12m R 385.0  14.2  51:22.10 java
```

### ① load average (1분, 5분, 15분 평균)
**"실행 중(R) + 실행 대기(R) + 디스크 등 대기(D)" 태스크 수의 평균**이다. CPU 사용률이 아니다!

| 상황 (4코어 기준) | 해석 |
|---|---|
| load ≈ 4 | 코어가 딱 바쁨 |
| load ≫ 4, CPU us/sy 높음 | CPU 가 부족 — 대기열이 쌓임 |
| load ≫ 4, CPU **idle 높음** | **D 상태 프로세스** 의심 (디스크·NFS 행) |
| 1분 > 15분 | 부하가 **증가 중** / 1분 < 15분 → 감소 중 |

### ② CPU 시간 분류

| 항목 | 의미 | 높으면 의심 |
|---|---|---|
| `us` | 사용자 코드 실행 | 앱 로직(무한루프, 정규식, 직렬화, GC) |
| `sy` | 커널 코드 실행 | 시스템콜 폭주, 컨텍스트 스위칭, 락 경합 |
| `ni` | nice 된 프로세스의 us | 배치 작업 |
| `id` | 유휴 | |
| `wa` | **I/O 완료 대기 중 유휴** | 느린 디스크 (05-disk) |
| `hi`/`si` | 하드웨어/소프트웨어 인터럽트 | 네트워크 패킷 폭주 (si) |
| `st` | **steal** — 하이퍼바이저가 다른 VM 에 CPU 를 줌 | 클라우드 VM 의 noisy neighbor, 크레딧 소진(t 계열 인스턴스) |

### ③ 프로세스 열
`PR/NI` 우선순위, `VIRT/RES/SHR` 메모리(04-memory), `S` 상태, `TIME+` 누적 CPU 시간.

## 3. 도구 모음

| 도구 | 용도 |
|---|---|
| `uptime` | load 만 빠르게 |
| `top -H -p PID` | 특정 프로세스의 **스레드별** CPU |
| `mpstat -P ALL 1` | **코어별** 사용률 — 한 코어만 100% 면 싱글 스레드 병목 |
| `pidstat -u 1` | 프로세스별 CPU 를 시계열로 (top 보다 기록하기 좋음) |
| `pidstat -t -p PID 1` | 스레드별 |
| `pidstat -w 1` | 컨텍스트 스위치 (cswch 자발적 / nvcswch 강제) |
| `vmstat 1` | `r`(run queue), `b`(I/O 대기), `cs`, `us sy id wa st` 를 한 줄에 |
| `sar -u`, `sar -q` | **과거** CPU/load 이력 (sysstat 수집 필요) — "어젯밤 3시에 무슨 일이?" |
| `ps -eo pid,%cpu,cmd --sort=-%cpu` | ⚠️ ps 의 %CPU 는 **프로세스 생애 평균**이라 순간값이 아님 |
| `strace -c -p PID` | 어떤 시스템콜을 많이 부르는지 (sy 가 높을 때) |
| `perf top` | 어떤 **함수**가 CPU 를 쓰는지 (커널 심볼 포함) |
| 언어별 | Java: `jstack`, Python: `py-spy`, Go: `pprof` |

```bash
# 부하 만들어 보며 도구 익히기
stress-ng --cpu 2 --timeout 60s &          # us 상승
stress-ng --switch 4 --timeout 60s &       # sy, cs 상승
mpstat -P ALL 1  /  vmstat 1  /  pidstat -u 1
```

## 4. 스레드 → 코드 추적 (Java 예)
1. `top` → CPU 높은 PID
2. `top -H -p PID` → CPU 높은 **TID**
3. `printf '%x\n' TID` → 16진수 (Java 스레드 덤프의 `nid=0x...`)
4. `jstack PID | grep -A 20 nid=0x<hex>` → 해당 스레드의 스택 = 원인 코드

## 5. cgroup 과 CPU 제한
컨테이너, systemd 서비스, k8s Pod 는 cgroup 으로 CPU 를 제한받는다.

```bash
cat /proc/PID/cgroup                              # 0::/system.slice/foo.service
cat /sys/fs/cgroup/system.slice/foo.service/cpu.max   # "20000 100000" = 100ms 중 20ms = 20%
cat /sys/fs/cgroup/system.slice/foo.service/cpu.stat  # nr_throttled, throttled_usec 증가 = 제한에 걸림
systemctl set-property foo.service CPUQuota=200%
systemd-cgtop                                      # cgroup 별 top
```
> 💡 "호스트 CPU 는 한가한데 앱만 느리다" → **throttling** 을 의심. k8s 의 `resources.limits.cpu` 가 대표적.

## 6. CPU 문제 진단 흐름

```
load / CPU 알람
 ├─ load 높음 + id 높음 ──▶ D 상태 프로세스? (ps STAT D, wchan) → 디스크/NFS (05-disk)
 ├─ wa 높음 ─────────────▶ 디스크 I/O (05-disk)
 ├─ st 높음 ─────────────▶ VM 호스트 문제 → 클라우드/인프라 팀
 ├─ si 높음 ─────────────▶ 네트워크 트래픽 (06-network)
 ├─ sy 높음 ─────────────▶ strace -c, pidstat -w (시스템콜/스위칭)
 └─ us 높음 ─────────────▶ top → PID → top -H → TID → 스택 덤프
       └─ 죽여도 다시 살아남? → PPID / systemctl status PID / crontab
 그리고 항상: "언제부터?" → sar -u, 배포 이력, 크론 시간
```


---

## ✅ 자가 점검
- [ ] 4코어 서버의 load 가 12 다. 바로 "CPU 부족" 이라고 말하면 안 되는 이유는?
- [ ] `wa` 가 높다는 건 CPU 가 바쁘다는 뜻인가?
- [ ] 클라우드 VM 에서 `st` 가 30% 라면 고객에게 뭐라고 안내하겠는가?
- [ ] 특정 Java 스레드가 CPU 를 먹는다. 스레드 덤프에서 어떻게 찾나?
