# 08. 동시성 — 고루틴, 채널, select, sync

> 예제 실행: `go run ./08-concurrency/examples`

Go가 백엔드에서 사랑받는 가장 큰 이유이다. 수천~수만 개의 동시 작업을 **가볍고 읽기 쉽게** 작성할 수 있다.

> 💡 **동시성(concurrency) vs 병렬성(parallelism)**
> - 동시성: 여러 작업을 **번갈아 가며 진행**하도록 구조화하는 것 (설계의 문제)
> - 병렬성: 여러 작업을 **물리적으로 동시에 실행**하는 것 (CPU 코어가 여럿일 때)
> Go 런타임은 고루틴들을 여러 OS 스레드(보통 CPU 코어 수만큼)에 나눠 실행하므로, 동시성 있게 짠 코드는 자동으로 병렬 실행된다.

---

## 1. 고루틴 (Goroutine)

함수 호출 앞에 **`go`** 만 붙이면 그 함수가 **새 고루틴에서 동시에** 실행된다.

```go
func say(msg string) { fmt.Println(msg) }

go say("hello")  // 새 고루틴에서 실행. 이 줄은 즉시 다음으로 넘어감
go func() {      // 익명 함수도 가능
    fmt.Println("world")
}()
```

- 고루틴은 OS 스레드가 아니라 **Go 런타임이 관리하는 경량 스레드**이다. 시작 스택이 몇 KB 라서 **수십만 개**를 띄워도 된다. (OS 스레드는 보통 MB 단위)
- ⚠️ **`main` 함수가 끝나면 다른 고루틴이 실행 중이어도 프로그램이 종료된다.** 고루틴이 끝나길 기다리려면 아래의 `WaitGroup` 이나 채널을 써야 한다. `time.Sleep` 으로 기다리는 건 테스트용 꼼수일 뿐이다.
- 고루틴은 반환값을 돌려줄 수 없다. 결과는 **채널**이나 공유 변수(+락)로 전달한다.

---

## 2. sync.WaitGroup — 여러 고루틴이 끝날 때까지 기다리기

```go
var wg sync.WaitGroup

for i := range 3 {
    wg.Add(1)            // ① 기다릴 고루틴 수 +1 (반드시 go 문 "전에" 호출)
    go func() {
        defer wg.Done()  // ② 끝나면 -1 (defer 로 확실하게)
        work(i)
    }()
}
wg.Wait()                // ③ 카운터가 0 이 될 때까지 블록
```

`wg.Add` 를 고루틴 **안에서** 호출하면, `wg.Wait()` 가 `Add` 보다 먼저 실행되어 기다리지 않고 지나쳐 버릴 수 있다.

---

## 3. 채널 (Channel) — 고루틴 간 통신

> **"메모리를 공유해서 통신하지 말고, 통신해서 메모리를 공유하라."**
> (Don't communicate by sharing memory; share memory by communicating.)

채널은 고루틴끼리 **값을 안전하게 주고받는 파이프**이다.

```go
ch := make(chan int) // int 를 주고받는 채널

go func() {
    ch <- 42         // 보내기 (send)
}()
v := <-ch            // 받기 (receive). 값이 올 때까지 블록
```

### 버퍼 없는 채널 vs 버퍼 있는 채널

```go
unbuf := make(chan int)    // 버퍼 0
buf := make(chan int, 3)   // 버퍼 3
```

| | 버퍼 없음 `make(chan T)` | 버퍼 있음 `make(chan T, n)` |
|---|---|---|
| 보내기 | **받는 쪽이 받을 때까지** 블록 | 버퍼가 **가득 찼을 때만** 블록 |
| 받기 | 보내는 쪽이 보낼 때까지 블록 | 버퍼가 **비었을 때만** 블록 |
| 특징 | 송신·수신이 만나는 "동기화 지점" | 생산/소비 속도 차이를 흡수 |

### close 와 range

```go
ch := make(chan int)
go func() {
    for i := range 3 {
        ch <- i
    }
    close(ch)          // 더 보낼 게 없다고 알림
}()

for v := range ch {    // close 될 때까지 계속 받음
    fmt.Println(v)
}

v, ok := <-ch          // 닫힌 채널: ok == false, v 는 제로 값 (블록 안 됨)
```

**채널 규칙 (외워두자):**

- **채널은 보내는 쪽이 닫는다.** 받는 쪽이 닫으면 보내는 쪽이 panic 할 수 있다.
- 닫힌 채널에 **보내면 panic**, 닫힌 채널을 **다시 닫아도 panic**.
- 닫힌 채널에서 **받으면 즉시 제로 값**이 나온다 (`ok == false`).
- 보낼 게 끝났음을 알릴 필요가 없다면 굳이 닫지 않아도 된다 (GC 가 회수).
- **nil 채널**에서 보내기/받기는 **영원히 블록**된다.

### 방향이 있는 채널 타입

함수 시그니처에서 채널의 용도를 제한하면 실수를 컴파일러가 잡아준다.

```go
func producer(out chan<- int) { out <- 1 } // 보내기 전용
func consumer(in <-chan int)  { <-in }     // 받기 전용
```

---

## 4. select — 여러 채널 중 준비된 것 처리

```go
select {
case v := <-ch1:
    fmt.Println("ch1:", v)
case ch2 <- 10:
    fmt.Println("ch2 로 보냄")
case <-time.After(1 * time.Second):
    fmt.Println("1초 타임아웃")
default:
    fmt.Println("아무것도 준비 안 됨 (default 가 있으면 블록하지 않음)")
}
```

- 여러 case 가 동시에 준비되면 **무작위로 하나**를 고른다.
- `default` 가 없으면 하나라도 준비될 때까지 블록한다.
- **타임아웃**, **취소 신호 대기**(09장 `ctx.Done()`), **논블로킹 송수신**에 쓴다.

---

## 5. 공유 메모리와 sync.Mutex

채널이 항상 정답은 아니다. **여러 고루틴이 같은 변수(맵, 카운터 등)를 수정**한다면 `sync.Mutex` 로 보호한다.

```go
type Counter struct {
    mu sync.Mutex
    n  int
}

func (c *Counter) Inc() {
    c.mu.Lock()         // 다른 고루틴은 여기서 대기
    defer c.mu.Unlock() // 함수가 끝나면 해제
    c.n++
}
```

- 보호 없이 여러 고루틴이 동시에 `c.n++` 하면 **데이터 레이스(data race)** 로 값이 틀어진다. `n++` 은 "읽기 → 더하기 → 쓰기" 3단계라서 중간에 다른 고루틴이 끼어들 수 있기 때문이다.
- **맵은 동시 쓰기에 안전하지 않다.** 동시 쓰기가 감지되면 런타임이 `fatal error: concurrent map writes` 로 프로그램을 죽인다.
- `sync.RWMutex`: 읽기는 여럿이 동시에(`RLock`), 쓰기는 혼자(`Lock`). 읽기가 훨씬 많을 때 사용.
- Mutex 를 가진 구조체는 **복사하면 안 된다** → 포인터 리시버 사용 (04장).
- 단순 카운터라면 `sync/atomic` 패키지(`atomic.Int64`)도 있다.

### 채널 vs Mutex 선택 기준
- **데이터의 소유권을 넘기거나, 작업을 분배하거나, 이벤트를 알릴 때** → 채널
- **캐시, 카운터처럼 공유 상태를 보호할 때** → Mutex

---

## 6. 레이스 디텍터 (Race Detector)

```bash
go test -race ./...
go run -race main.go
```

`-race` 플래그를 붙이면 실행 중 데이터 레이스를 감지해서 **어느 줄에서 충돌했는지** 알려준다. 동시성 코드는 반드시 `-race` 로 테스트하자. (cgo 가 필요하므로 gcc 가 설치되어 있어야 한다.)

---

## 7. 데드락 (Deadlock)

모든 고루틴이 서로를 기다리며 멈추면 런타임이 감지해 종료한다.

```go
ch := make(chan int)
ch <- 1 // 받을 고루틴이 없으므로 영원히 블록
// fatal error: all goroutines are asleep - deadlock!
```

흔한 원인: 버퍼 없는 채널에 같은 고루틴에서 보내고 받기 / `close` 를 안 해서 `range` 가 끝나지 않음 / `wg.Done()` 누락.

### 고루틴 누수 (Goroutine Leak)

데드락은 런타임이 잡아주지만, **일부 고루틴만 영원히 블록**되면 아무 에러 없이 메모리만 계속 샌다. 예: 결과를 보내려는데 아무도 안 받는 고루틴. 서버처럼 오래 도는 프로그램에서 치명적이다. → 버퍼 채널, `context` 취소(09장)로 예방한다.

---

## 8. 대표 패턴

### 워커 풀 (Worker Pool)
작업 채널 하나에 고정된 개수의 워커 고루틴이 붙어서 작업을 나눠 처리한다. **동시 실행 수를 제한**할 때 쓴다 (DB 커넥션, 외부 API 호출 제한 등).

```
jobs ──▶ [worker1] ──┐
     ──▶ [worker2] ──┼──▶ results
     ──▶ [worker3] ──┘
```

### 팬인 (Fan-in)
여러 채널의 결과를 하나의 채널로 합친다. 모든 입력 채널이 끝났을 때 출력 채널을 닫기 위해 **WaitGroup 을 쓰고, 별도 고루틴에서 `wg.Wait()` 후 close** 하는 것이 정석이다.
