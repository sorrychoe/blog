# 06. 네트워크 — "접속이 안 돼요", "느려요"

> "접속이 안 된다" 는 한 문장 뒤에는 DNS, 라우팅, 방화벽, 포트, 프로세스, 애플리케이션 등 수십 가지 원인이 숨어 있다.
> **에러 메시지를 정확히 읽고, 아래 계층부터 하나씩 확인하는 습관**이 핵심이다.

## 학습 목표
- `ip`, `ss`, `ping`, `dig`, `curl`, `tcpdump` 로 계층별 점검을 수행한다.
- **Connection refused / timed out / No route to host / Could not resolve host** 의 차이를 즉시 판별한다.
- TCP 상태(LISTEN, ESTABLISHED, TIME_WAIT, CLOSE_WAIT)를 보고 문제 지점을 추론한다.
- 방화벽(iptables/nftables), 지연·손실(tc), DNS 설정 문제를 직접 만들고 고친다.

## 📖 개념 정리

👉 [개념 정리 읽기](1-concept/)
