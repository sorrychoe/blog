# 05. 디스크 · 파일시스템 · I/O — "No space left on device"

> 디스크 가득 참은 **장애 원인 1위권**이다. 로그가 안 써지고, DB 가 멈추고, 심지어 SSH 로그인도 안 된다.
> 그런데 "가득 찼다"의 종류가 여러 가지라는 걸 아는 사람은 많지 않다.

## 학습 목표
- 블록 장치 → 파티션 → 파일시스템 → 마운트 구조를 이해한다.
- 디스크 가득 참의 3가지 유형(**용량**, **inode**, **삭제됐지만 열린 파일**)을 구분해 해결한다.
- `iostat` 으로 디스크 병목을 판단하고, I/O 를 일으키는 프로세스를 찾는다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 1~2절: `lsblk -f`, `df -hT`, `df -i`, `du -xh --max-depth=1 / | sort -h` 를 직접 실행.
- 4절의 "삭제됐지만 열린 파일" 원리 그림을 이해하고 넘어가자.
- 8절 진단 흐름도: 에러 메시지가 **같아도 원인은 다를 수 있다**.

---

## 1. 구조

```
물리 디스크 /dev/sda ─┬─ 파티션 /dev/sda1 ── ext4 ── mount ▶ /
                     └─ 파티션 /dev/sda2 ── LVM PV ── VG ── LV /dev/vg0/data ── xfs ── mount ▶ /data
```

```bash
lsblk -f                 # 장치 트리 + 파일시스템 + UUID + 마운트 위치
df -hT                   # 마운트별 용량 + FS 타입
findmnt                  # 마운트 트리
cat /etc/fstab           # 부팅 시 마운트 목록
blkid                    # UUID 확인
```

### `/etc/fstab`
```
UUID=1234-abcd  /data  xfs  defaults,nofail  0  2
#  장치          위치   타입  옵션             dump fsck순서
```
> ⚠️ fstab 오타 = **부팅 실패(emergency mode)**. 수정 후 반드시 `mount -a` 로 검증하자. 추가 디스크엔 `nofail` 옵션을 습관적으로.

## 2. 용량 확인

```bash
df -h                                          # 마운트별 사용률
df -i                                          # 🔥 inode 사용률 (잊기 쉬움)
du -sh /var/log                                # 디렉터리 합계
du -xh --max-depth=1 / 2>/dev/null | sort -h   # 🔥 어느 하위 디렉터리가 큰가 (-x: 다른 FS 로 안 넘어감)
find / -xdev -type f -size +100M -exec ls -lh {} + 2>/dev/null   # 큰 파일
ncdu -x /                                      # 대화형 탐색
```

### 자주 범인인 곳

| 위치 | 정리 방법 |
|---|---|
| `/var/log/*` (로테이트 안 된 로그) | `logrotate`, 오래된 `.gz` 삭제 |
| `/var/log/journal` | `journalctl --disk-usage`, `journalctl --vacuum-size=500M` |
| 코어 덤프 (`core.*`, `/var/lib/systemd/coredump`) | 분석 후 삭제 |
| `/tmp`, `/var/tmp` | 오래된 파일 삭제 |
| Docker (`/var/lib/docker`) | `docker system df`, `docker system prune` |
| 패키지 캐시 | `apt clean` / `dnf clean all` |
| 삭제됐지만 열린 파일 | `lsof +L1` → 아래 4절 |

> ⚠️ 쓰고 있는 로그 파일을 `rm` 하지 말자. 공간이 반환되지 않는다(4절). 비우려면 `: > app.log` 또는 `truncate -s 0 app.log`.

## 3. inode 고갈
파일 하나 = inode 하나. 용량이 남아도 **inode 가 다 떨어지면 파일을 만들 수 없다** (같은 에러 메시지 `No space left on device`!).

- 범인: 세션 파일, 메일 큐, 캐시 썸네일 등 **작은 파일 수백만 개**
```bash
df -i
# 파일 개수가 많은 디렉터리 찾기
find / -xdev -type f 2>/dev/null | cut -d/ -f2-3 | sort | uniq -c | sort -rn | head
for d in /var/*; do echo "$(find "$d" -xdev | wc -l) $d"; done | sort -rn | head
```

## 4. 삭제됐지만 열려 있는 파일 — `df` 와 `du` 가 다를 때
```
rm app.log  →  디렉터리에서 이름만 삭제 (link count 0)
               하지만 프로세스가 fd 로 열고 있으면 inode 와 데이터는 그대로!
               → df: 사용 중 / du: 안 보임
```
```bash
lsof +L1                              # link count < 1 (= 삭제된) 열린 파일
ls -l /proc/*/fd 2>/dev/null | grep deleted
# 해결 1: 프로세스 재시작 (fd 가 닫히며 반환)
# 해결 2: 재시작 불가 시 fd 를 통해 내용 비우기
: > /proc/<PID>/fd/<FD번호>
```

## 5. 디스크 I/O 성능

```bash
iostat -xz 1        # 장치별 상세 (sysstat)
```

| 열 | 의미 | 판단 |
|---|---|---|
| `r/s`, `w/s` | 초당 읽기/쓰기 요청 수 (IOPS) | |
| `rkB/s`, `wkB/s` | 처리량 | |
| `r_await`, `w_await` | 요청 1건 평균 대기+처리 시간(ms) | SSD 수 ms, HDD 10ms+ 이면 느림 |
| `aqu-sz` | 평균 대기열 길이 | 1 이상 지속 → 밀림 |
| `%util` | 장치가 바빴던 시간 비율 | HDD 는 100% = 포화. SSD/NVMe/RAID 는 100% 여도 여유 있을 수 있음 |

```bash
pidstat -d 1        # 프로세스별 kB_rd/s kB_wr/s, iodelay
iotop -o            # 실제 I/O 중인 프로세스만 (root, 커널 지원 필요)
cat /proc/PID/io    # read_bytes / write_bytes 누적
vmstat 1            # wa, b 열
ionice -c3 -p PID   # I/O 우선순위를 idle 로
```

## 6. 파일시스템 오류
```bash
dmesg -T | grep -iE 'error|ext4|xfs|I/O'
mount | grep -w ro             # 오류로 read-only 로 재마운트됐는지
```

- ext4 는 오류 감지 시 `errors=remount-ro` 로 **읽기 전용 전환** → "Read-only file system" 에러.
- 복구: 언마운트 후 `fsck -y /dev/sdX` (ext4) / `xfs_repair` (xfs). **마운트된 상태에서 fsck 금지.**

## 7. 용량 늘리기 (LVM, 클라우드)
```bash
# 클라우드 콘솔에서 디스크 크기 증설 후
growpart /dev/sda 2            # 파티션 확장
pvresize /dev/sda2             # LVM PV 확장
lvextend -r -l +100%FREE /dev/vg0/data   # LV 확장 + 파일시스템 확장(-r)
# LVM 이 아니라면: resize2fs /dev/sda1 (ext4) / xfs_growfs /data (xfs)
```

## 8. 진단 흐름

```
"No space left on device"
 ├─ df -h 100%? ── 예 ─▶ du -xh --max-depth=1 | sort -h 로 내려가며 찾기
 │                        └─ du 합계가 df 보다 훨씬 작다? ─▶ lsof +L1 (삭제된 열린 파일)
 │                        └─ 마운트 아래 숨은 파일? (마운트 전에 쓰인 파일은 마운트에 가려짐)
 ├─ df -i 100%? ── 예 ─▶ 파일 개수 많은 디렉터리 찾기
 └─ 둘 다 아님 ────────▶ 쿼터? read-only? 다른 마운트 경로를 보고 있지 않나?
```


---

## ✅ 자가 점검
- [ ] `df` 는 95%, `du -sh /` 는 50% 라면 가능한 원인 2가지는?
- [ ] 운영 중인 서비스의 10GB 로그를 지금 당장 비워야 한다. 어떻게?
- [ ] `%util` 100% 인데 문제가 아닐 수 있는 경우는?
- [ ] fstab 에 새 디스크를 추가할 때 실수하면 어떤 일이 생기고, 어떻게 예방하나?
