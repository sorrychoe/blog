# 06. 네트워크 — "접속이 안 돼요", "느려요"

> "접속이 안 된다" 는 한 문장 뒤에는 DNS, 라우팅, 방화벽, 포트, 프로세스, 애플리케이션 등 수십 가지 원인이 숨어 있다.
> **에러 메시지를 정확히 읽고, 아래 계층부터 하나씩 확인하는 습관**이 핵심이다.

## 학습 목표
- `ip`, `ss`, `ping`, `dig`, `curl`, `tcpdump` 로 계층별 점검을 수행한다.
- **Connection refused / timed out / No route to host / Could not resolve host** 의 차이를 즉시 판별한다.
- TCP 상태(LISTEN, ESTABLISHED, TIME_WAIT, CLOSE_WAIT)를 보고 문제 지점을 추론한다.
- 방화벽(iptables/nftables), 지연·손실(tc), DNS 설정 문제를 직접 만들고 고친다.

> 용어가 낯설면 [쉬운 설명서(CONCEPTS.md)](../CONCEPTS.md) 를 함께 펴두자.

**읽을 때 포인트**

- **2절 에러 메시지 표가 이 모듈의 핵심**이다.
- 4절: `ss -tlnp`, `ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c` 를 직접 실행하고 LISTEN 주소(0.0.0.0 vs 127.0.0.1)를 읽어보자.
- 5절: `curl -w` 타이밍 한 줄을 실제 사이트에 써보자.

---

## 1. 계층별 점검 순서

```
 [L7 애플리케이션]  curl -v http://host:port/path      HTTP 상태코드, TLS, 응답시간
 [L4 전송]          ss -tlnp / nc -zv host port         포트 LISTEN? 방화벽?
 [DNS]              dig host / getent hosts host        이름 → IP 가 맞나?
 [L3 네트워크]      ping / ip route / traceroute / mtr  경로, 지연, 손실
 [L2 링크]          ip link / ip neigh                  인터페이스 UP? ARP?
```
> 💡 **양쪽에서** 확인하자. 클라이언트에서 안 되면 서버에서 `ss -tlnp`, 서버 자체에서 `curl localhost` 를 해보면 범위가 절반으로 줄어든다.

## 2. 에러 메시지 → 의미 (🔥 가장 중요)

| 메시지 | 의미 | 의심할 것 |
|---|---|---|
| `Connection refused` | 상대 호스트에 도달했으나 **그 포트에 LISTEN 하는 프로세스가 없음** (RST 응답) | 서비스 죽음, 포트 다름, `127.0.0.1` 에만 바인드, 방화벽 REJECT |
| `Connection timed out` | 응답이 **아예 없음** (SYN 이 버려짐) | 방화벽 DROP, 보안그룹, 라우팅, 호스트 다운 |
| `No route to host` | 라우팅 불가 또는 ICMP host-unreachable | 라우트 없음, ARP 실패, 방화벽 REJECT(icmp-host-prohibited) |
| `Could not resolve host` / `Name or service not known` | DNS 실패 | `/etc/resolv.conf`, `/etc/hosts`, DNS 서버 |
| `Connection reset by peer` | 연결 중 상대가 RST | 앱 크래시, LB/방화벽의 idle timeout, 프로토콜 불일치(HTTP↔HTTPS) |
| `SSL certificate problem` | TLS 검증 실패 | 인증서 만료, 체인 누락, 시간 오류, 호스트명 불일치 |
| HTTP `502` / `504` | 프록시(nginx, LB)는 살아 있으나 **백엔드**가 거부/무응답 | 백엔드 서비스 상태, upstream 주소 |

## 3. 인터페이스·주소·라우팅
```bash
ip -br addr                 # 인터페이스별 IP 요약
ip link                     # UP/DOWN, MTU
ip route                    # 라우팅 테이블 (default via = 게이트웨이)
ip route get 8.8.8.8        # 이 목적지로 갈 때 어떤 경로/출발 IP 를 쓰는가
ip neigh                    # ARP 테이블
ip -s link                  # 송수신 통계, errors/dropped
```
> `ifconfig`, `route`, `netstat` 은 구형(net-tools). 고객 서버(구형 CentOS 등)에서 만날 수 있으니 읽을 줄은 알아야 한다.

## 4. 소켓·포트 — `ss`
```bash
ss -tlnp                    # TCP LISTEN 포트 + 프로세스  (t:tcp l:listen n:숫자 p:프로세스)
ss -ulnp                    # UDP
ss -tanp                    # 모든 TCP 연결
ss -tan state established '( dport = :443 )'
ss -s                       # 상태별 요약
ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c   # 상태별 개수
```

### LISTEN 주소의 의미

| Local Address | 의미 |
|---|---|
| `0.0.0.0:80` / `*:80` / `[::]:80` | 모든 인터페이스에서 접속 가능 |
| `127.0.0.1:80` | **로컬에서만** 접속 가능 → 외부에선 refused |
| `10.0.0.5:80` | 해당 IP 로만 |

### TCP 상태
```
클라이언트                      서버
  SYN_SENT  ──── SYN ────▶     (LISTEN)
            ◀── SYN+ACK ──     SYN_RECV
ESTABLISHED ──── ACK ────▶     ESTABLISHED
 ... 데이터 ...
 FIN_WAIT_1 ──── FIN ────▶     CLOSE_WAIT   ← 앱이 close() 를 호출해야 다음 단계로
 FIN_WAIT_2 ◀─── ACK ────
            ◀─── FIN ────      LAST_ACK
 TIME_WAIT  ──── ACK ────▶     CLOSED
 (2MSL 대기 후 CLOSED)
```

| 많이 쌓이면 | 의미 |
|---|---|
| `TIME_WAIT` | 먼저 끊는 쪽에 쌓임. 대부분 정상. 짧은 연결을 대량으로 맺는 클라이언트 → 커넥션 풀/keepalive 사용 |
| `CLOSE_WAIT` | **상대는 끊었는데 내 앱이 소켓을 안 닫음 → 앱 버그**. 결국 "Too many open files" |
| `SYN_RECV` | SYN flood 또는 backlog 부족 |
| `SYN_SENT` | 상대가 응답 안 함 (방화벽 DROP) |

## 5. 연결 테스트
```bash
ping -c 4 host                          # ICMP (막혀 있는 곳 많음 — 안 된다고 다운은 아님)
nc -zv host 443                         # 포트 열림 확인
timeout 3 bash -c '</dev/tcp/host/443' && echo open   # nc 도 없을 때
curl -v http://host:port/               # 연결·요청·응답 헤더 전부
curl -o /dev/null -s -w 'dns:%{time_namelookup} connect:%{time_connect} tls:%{time_appconnect} ttfb:%{time_starttransfer} total:%{time_total}\n' https://example.com
curl --resolve example.com:443:1.2.3.4 https://example.com   # DNS 무시하고 특정 IP 로
traceroute -T -p 443 host               # TCP 로 경로 추적
mtr -rwc 50 host                        # 구간별 지연·손실 리포트 (고객사 네트워크팀에 전달용)
```

## 6. DNS
```bash
cat /etc/resolv.conf                    # nameserver, search 도메인
cat /etc/hosts                          # 로컬 고정 매핑
grep hosts /etc/nsswitch.conf           # 조회 순서 (files dns = hosts 파일 먼저)
getent hosts example.com                # ✅ 앱과 똑같은 방식(nsswitch)으로 조회
dig example.com                         # ⚠️ DNS 서버에만 질의 (/etc/hosts 무시)
dig @8.8.8.8 example.com +short         # 특정 DNS 서버로
dig -x 8.8.8.8                          # 역방향
resolvectl status                       # systemd-resolved 사용 시
```
> ⚠️ `dig` 은 되는데 앱은 안 된다 / 그 반대 → `/etc/hosts` 와 `nsswitch.conf` 를 의심.

## 7. 패킷 캡처 — `tcpdump`
```bash
tcpdump -i any -nn port 8080                 # 포트 필터
tcpdump -i eth0 -nn host 10.0.0.5 and tcp    # 호스트 + 프로토콜
tcpdump -i any -nn 'tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'   # SYN/RST 만
tcpdump -i any -A -s0 port 80                # 페이로드를 ASCII 로
tcpdump -i any -w cap.pcap port 443          # 파일로 저장 → Wireshark 분석 / 벤더에 전달
```
플래그: `[S]` SYN, `[S.]` SYN-ACK, `[.]` ACK, `[P.]` PUSH, `[F.]` FIN, `[R]` RST

## 8. 방화벽
```bash
iptables -L -n -v --line-numbers        # 규칙 + 패킷 카운터 (카운터 증가 = 매칭 중)
iptables -S                             # 명령 형태로 출력
nft list ruleset                        # nftables (최신 배포판의 실제 백엔드)
ufw status verbose                      # Ubuntu
firewall-cmd --list-all                 # RHEL/CentOS
```

- `DROP` → 상대는 **timeout**, `REJECT` → 상대는 **refused / no route**
- 클라우드는 OS 방화벽 외에 **보안그룹 / NACL** 이 있다. 둘 다 확인!

## 9. 지연·손실 시뮬레이션 — `tc netem`
```bash
tc qdisc add dev eth0 root netem delay 200ms 50ms loss 5%
tc qdisc show dev eth0
tc qdisc del dev eth0 root
```

## 10. 커널 네트워크 파라미터 (참고)
```bash
sysctl net.core.somaxconn               # listen backlog 최대
sysctl net.ipv4.ip_local_port_range     # 클라이언트 임시 포트 범위
sysctl net.ipv4.tcp_tw_reuse
sysctl net.ipv4.ip_forward              # 라우터/컨테이너 호스트에서 1
```


---

## ✅ 자가 점검
- [ ] refused 와 timeout 을 보고 각각 무엇부터 확인하겠는가?
- [ ] 서버에서 `curl localhost:8080` 은 되는데 외부에선 refused. 가장 먼저 볼 것은?
- [ ] `dig` 으로는 정상인데 앱은 엉뚱한 IP 로 접속한다. 왜?
- [ ] CLOSE_WAIT 이 수천 개다. 서버와 클라이언트 중 누구의 문제인가?
- [ ] 고객사 네트워크팀에 "중간 구간 손실" 을 증명하려면 어떤 자료를 줄 것인가?
