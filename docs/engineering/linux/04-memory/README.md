# 04. 메모리 — "free 가 거의 없어요!", "프로세스가 갑자기 죽었어요"

> 메모리 문의의 절반은 **오해**("free 가 100MB 밖에 없어요!")이고, 나머지 절반은 **누수**와 **OOM Killer** 이다.
> 둘을 구분하는 것부터 시작한다.

## 학습 목표
- `free` 의 `free` 와 `available` 의 차이를 설명하고, buff/cache 가 "사용 중"이 아님을 이해한다.
- VSZ / RSS / PSS 를 구분하고, 프로세스 메모리 증가 추세로 **누수를 판별**한다.
- OOM Killer 가 동작한 **증거**를 찾고, cgroup 메모리 제한과 연결해 원인을 설명한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 1절: `free -h` 를 쳐서 `free` 와 `available` 의 차이를 내 화면에서 확인.
- 3절: `ps -eo pid,rss,vsz,cmd --sort=-rss | head` 와 `cat /proc/1/smaps_rollup` 을 직접 비교.
- 5절 OOM 로그 형식을 눈에 익혀두자.

---

## 1. `free -h` 읽기

```
               total        used        free      shared  buff/cache   available
Mem:           7.6Gi       2.1Gi       312Mi        45Mi       5.2Gi       5.2Gi
Swap:          2.0Gi          0B       2.0Gi
```

| 열 | 의미 |
|---|---|
| `used` | 프로세스 등이 실제 사용 중 |
| `free` | **아무 데도 안 쓰는** 메모리. 리눅스는 놀리는 메모리를 아까워하므로 원래 작다 |
| `buff/cache` | 디스크 캐시(page cache) + 커널 버퍼. **필요하면 즉시 반환 가능** |
| `available` | **새 프로그램이 실제로 쓸 수 있는 양** (free + 회수 가능한 cache) ← 🔥 이것을 봐야 함 |

> 💬 고객 응대 예: "free 가 312MB 이지만 available 이 5.2GB 이므로 메모리는 충분합니다. 남는 메모리를 디스크 캐시로 활용해 성능을 높이고 있는 정상 상태입니다." ([linuxatemyram.com](https://www.linuxatemyram.com/))

## 2. `/proc/meminfo` 주요 항목
```bash
grep -E 'MemTotal|MemFree|MemAvailable|^Cached|Buffers|SwapTotal|SwapFree|Dirty|Slab|SReclaimable|Shmem|AnonPages' /proc/meminfo
```

| 항목 | 의미 |
|---|---|
| `AnonPages` | 프로세스의 힙·스택 (파일과 연결되지 않은 메모리) |
| `Cached` | page cache |
| `Dirty` | 디스크에 아직 안 쓴 캐시 |
| `Shmem` | 공유 메모리, **tmpfs** (`/dev/shm`, `/run`) — 캐시처럼 보이지만 **회수 불가!** |
| `Slab` / `SReclaimable` | 커널 객체 캐시 (`slabtop`). dentry/inode 캐시가 수 GB 로 커지는 경우 있음 |

## 3. 프로세스 메모리 지표

| 지표 | 의미 | 함정 |
|---|---|---|
| `VSZ`/`VIRT` | 가상 주소 공간 크기 | 예약만 한 것도 포함 → **무시해도 됨** (JVM 은 수십 GB 로 보이기도) |
| `RSS`/`RES` | 실제 물리 메모리에 올라온 양 | 공유 라이브러리를 **중복 계산** |
| `PSS` | 공유 페이지를 공유한 프로세스 수로 나눈 값 | 합산하면 실제 사용량에 가까움 |
| `USS` | 그 프로세스만 쓰는 메모리 | 죽이면 반환되는 양 |

```bash
ps -eo pid,rss,vsz,cmd --sort=-rss | head        # RSS 상위 (KB)
cat /proc/PID/status | grep -E 'VmRSS|VmSwap|VmHWM'   # VmHWM = 최대 RSS
cat /proc/PID/smaps_rollup                        # Pss, Private 등
pmap -x PID | tail -1
pidstat -r 1                                      # 시계열 (minflt, majflt, RSS)
```

## 4. 스왑
- 메모리가 부족하면 덜 쓰는 페이지를 디스크로 내보냄. `vmstat 1` 의 **`si`/`so`** 가 계속 0 이 아니면 **스래싱(thrashing)** — 서버가 극도로 느려짐.
- `cat /proc/sys/vm/swappiness` (0~100, 높을수록 적극적으로 스왑)
- "스왑 사용량이 있다" 자체는 문제가 아님. **지금 스왑 in/out 이 일어나는가**가 문제.
- 어떤 프로세스가 스왑에 있나: `grep VmSwap /proc/*/status | sort -k2 -n | tail`

## 5. OOM Killer
메모리가 진짜로 바닥나면 커널이 **oom_score 가 가장 높은 프로세스를 SIGKILL** 한다.

```bash
dmesg -T | grep -iE 'out of memory|oom|killed process'
journalctl -k | grep -i oom
cat /proc/PID/oom_score          # 높을수록 먼저 죽음
echo -1000 > /proc/PID/oom_score_adj   # 절대 죽이지 마 (sshd 등). 1000 = 먼저 죽여
systemctl show -p OOMScoreAdjust <svc>
```

로그 예:
```
Memory cgroup out of memory: Killed process 4211 (java) total-vm:8123456kB, anon-rss:1048576kB ...
```

- `Out of memory:` → 시스템 전체 부족
- `Memory cgroup out of memory:` → **cgroup 제한**(컨테이너 limit, systemd `MemoryMax`) 초과 — 호스트에 메모리가 남아도 죽는다!

### cgroup 메모리
```bash
cat /sys/fs/cgroup/<path>/memory.max       # 한도
cat /sys/fs/cgroup/<path>/memory.current   # 현재
cat /sys/fs/cgroup/<path>/memory.events    # oom, oom_kill 횟수
systemctl set-property foo.service MemoryMax=512M
```
> k8s 에서 Pod 상태가 `OOMKilled` (exit code **137** = 128 + 9(SIGKILL)) 이면 이 경우이다.

## 6. 메모리 누수 판별
**한 번의 스냅샷으로는 알 수 없다. 추세를 봐야 한다.**
```bash
# 10초마다 RSS 기록
while true; do echo "$(date +%T) $(ps -o rss= -p PID)"; sleep 10; done | tee rss.log
pidstat -r -p PID 10
sar -r 1     # 시스템 전체
```

- 부하와 무관하게 **단조 증가** → 누수 의심
- 부하에 따라 올랐다 내려감 → 정상 (캐시, GC)
- JVM: RSS ≈ Heap(Xmx) + Metaspace + 스레드 스택 × 스레드 수 + Direct buffer. **Xmx 보다 RSS 가 큰 것은 정상**.

## 7. 진단 흐름

```
"메모리 부족" 문의
 ├─ free 의 available 이 충분? ─▶ 오해. 캐시 설명
 ├─ vmstat si/so 계속 발생? ─────▶ 스래싱. RSS 상위 프로세스 확인
 ├─ 프로세스가 갑자기 죽음? ─────▶ dmesg / journalctl -k 에서 OOM 확인
 │     └─ "Memory cgroup" ? ─────▶ 컨테이너/서비스 limit 확인 (호스트 여유와 무관)
 ├─ RSS 가 계속 증가? ───────────▶ 누수. 증가율 측정 → 고갈 시점 예측 → 임시조치(재시작/limit) + 개발팀 전달(heap dump)
 └─ used 는 작은데 available 도 작음? ─▶ Shmem(tmpfs), Slab 확인
```


---

## ✅ 자가 점검
- [ ] free 100MB, available 6GB 인 서버. 메모리 증설이 필요한가?
- [ ] RSS 를 전부 더했더니 실제 메모리보다 크다. 왜?
- [ ] 컨테이너가 exit code 137 로 죽었다. 어디부터 보겠는가?
- [ ] 메모리 누수를 고객에게 보고할 때 어떤 데이터를 첨부해야 설득력이 있을까?
