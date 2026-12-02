# 10. 장애 대응 — 종합 실전

> 지금까지 배운 도구를 **순서 있게, 침착하게** 적용하는 법을 익힌다.
> 솔루션 엔지니어에게 장애 대응은 기술만이 아니라 **커뮤니케이션과 기록**의 일이기도 한다.

## 학습 목표
- 장애 대응 프로세스(탐지 → 영향 파악 → 완화 → 원인 분석 → 재발 방지)를 따른다.
- "서버 접속 60초" 체크리스트로 큰 그림을 빠르게 파악한다.
- 여러 원인이 겹친 장애를 계층별로 분리해 해결한다.
- 진단 정보 수집 스크립트와 장애 보고서를 작성한다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- 2절 "첫 60초 체크리스트" 10줄을 **외워서 칠 수 있을 때까지** 반복하자.
- 5절 HTTP 상태코드 표(502/504/500)는 자주 쓰인다.
- 장애 보고서는 [postmortem-template.md](postmortem-template.md) 양식을 참고하자.

---

## 1. 장애 대응 프로세스

```
 탐지 ─▶ 상황 파악 ─▶ 완화(복구 우선!) ─▶ 원인 분석 ─▶ 재발 방지 ─▶ 보고서
  │        │             │                   │
  │        │             └ 재시작, 롤백, 트래픽 우회 — "왜" 보다 "서비스 복구" 가 먼저
  │        └ 영향 범위(누가, 얼마나), 언제부터, 최근 변경 사항
  └ 알람, 고객 문의
```

### 대응 중 원칙
1. **복구가 원인 분석보다 먼저**. 단, 복구 전에 증거(로그, 스냅샷)를 **10초만이라도** 남겨라: `top -b -n1 > /tmp/top.txt; ss -tanp > /tmp/ss.txt; journalctl -n 500 > /tmp/j.txt`
2. **한 번에 하나만 바꾸고**, 바꾼 것은 기록하라. (여러 개를 동시에 바꾸면 무엇이 효과였는지 모름)
3. **추측 대신 증거**. "아마 메모리 때문일 거예요" → `dmesg | grep -i oom` 결과로 말하기.
4. 고객 서버에서 **되돌릴 수 없는 작업**(삭제, 재부팅, 설정 변경)은 고객 승인 후. 명령은 미리 공유.
5. 주기적으로 상황 공유: "현재 파악된 사실 / 진행 중인 조치 / 다음 업데이트 시각".

## 2. 서버 접속 후 첫 60초 체크리스트 🔥

```bash
uptime                        # ① load 추세 (1·5·15분)
dmesg -T | tail -20           # ② 커널 경고: OOM, I/O error, segfault
vmstat 1 5                    # ③ r(대기), b(I/O대기), si/so(스왑), us/sy/wa/st
mpstat -P ALL 1 3             # ④ 코어별 불균형 (싱글스레드 병목)
pidstat 1 3                   # ⑤ 프로세스별 CPU
iostat -xz 1 3                # ⑥ 디스크 await, %util
free -m                       # ⑦ available, swap
sar -n DEV 1 3                # ⑧ 네트워크 처리량
sar -n TCP,ETCP 1 3           # ⑨ 연결 생성률, 재전송
top                           # ⑩ 전체 확인
# + 솔루션 엔지니어 추가 항목
df -h; df -i                  # 디스크·inode
systemctl --failed            # 실패한 서비스
journalctl -p err -S -1h      # 최근 1시간 에러
last -x | head                # 재부팅 이력
```
(Brendan Gregg, "Linux Performance Analysis in 60,000 Milliseconds")

## 3. USE 방법론 — 빠짐없이 보기
각 자원(Resource)마다 **U**tilization(사용률), **S**aturation(포화/대기), **E**rrors(에러)를 확인한다.

| 자원 | Utilization | Saturation | Errors |
|---|---|---|---|
| CPU | `mpstat` us+sy | `vmstat` r > 코어 수, load | `dmesg` (MCE) |
| 메모리 | `free` used | `vmstat` si/so, OOM | `dmesg` OOM |
| 디스크 I/O | `iostat` %util | `iostat` aqu-sz, await | `dmesg` I/O error |
| 디스크 용량 | `df -h`, `df -i` | — | "No space left" |
| 네트워크 | `sar -n DEV` | 재전송 (`sar -n ETCP`), drop | `ip -s link` errors |
| 파일 디스크립터 | `ls /proc/PID/fd \| wc -l` | limit 근접 | "Too many open files" |

## 4. "서버가 죽었어요" — 범위 좁히기

```
ping 됨? ─ 아니오 ─▶ 콘솔(IPMI/클라우드 시리얼)로 접속: 커널 패닉? 부팅 중 멈춤(fstab)? 네트워크 설정?
   │                  클라우드 콘솔: 인스턴스 상태 체크, 스크린샷
   예
SSH 됨? ─ 아니오 ─▶ 포트 22 응답? (nc -zv) / sshd 죽음? / 리소스 고갈로 fork 불가? / 디스크 full 로 로그인 실패?
   │
   예
서비스만 안 됨 ─▶ 프로세스 살아있나? → 포트 LISTEN? → 로컬 curl? → 로그
```

## 5. HTTP 상태코드로 계층 좁히기 (리버스 프록시 구성)

| 코드 | 의미 | 볼 곳 |
|---|---|---|
| 502 Bad Gateway | 프록시가 백엔드 연결 실패/비정상 응답 | 백엔드 프로세스·포트, 프록시 upstream 설정 |
| 503 Service Unavailable | 백엔드 없음/과부하/점검 | LB 헬스체크, 백엔드 수 |
| 504 Gateway Timeout | 백엔드 무응답 | 방화벽 DROP, 백엔드 행, 느린 쿼리 |
| 500 Internal Server Error | 백엔드가 응답은 했으나 내부 오류 | **애플리케이션 로그** (권한, DB, 예외) |

## 6. 커뮤니케이션 템플릿
```
[장애 공유] 쇼핑몰 주문 불가 — 10:20 업데이트
- 현상: 10:02부터 쇼핑몰 접속 시 502 오류
- 영향: 전체 사용자 주문 불가
- 파악된 원인: 백엔드 로그 볼륨 용량 부족으로 백엔드 기동 실패 (확인됨)
- 진행 중: 로그 정리 후 백엔드 재기동 중, 추가 원인 확인 중
- 다음 공유: 10:40
```

## 7. 장애 보고서
[postmortem-template.md](postmortem-template.md) — 타임라인, 근본 원인(5 Whys), 재발 방지 항목.


---

## ✅ 최종 자가 점검
- [ ] 알람을 받고 서버에 접속했다. 처음 1분 동안 칠 명령 10개를 외워서 칠 수 있다.
- [ ] 502 / 504 / 500 을 보고 각각 어디부터 볼지 즉시 말할 수 있다.
- [ ] 장애 중 고객에게 보낼 상황 공유 메시지를 쓸 수 있다.
- [ ] 장애 보고서에 "직접 원인" 과 "근본 원인" 을 구분해 쓸 수 있다.
