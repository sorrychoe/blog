# 09. context — 취소, 타임아웃, 요청 범위 값

> 예제 실행: `go run ./09-context/examples`

백엔드 서버에서 요청 하나는 DB 조회, 외부 API 호출, 캐시 조회 등 **여러 고루틴으로 퍼져 나간다.** 그런데 사용자가 브라우저를 닫거나, 응답 시간 제한(예: 3초)이 지나면 어떻게 할까? 그 아래에서 돌고 있는 모든 작업을 **멈추라고 알려야** 한다. 그렇지 않으면 아무도 받지 않을 결과를 위해 자원을 낭비한다.

`context.Context` 는 바로 이 **"취소 신호와 마감 시간을 호출 트리 전체에 전파하는"** 표준 도구이다.

---

## 1. Context 인터페이스

```go
type Context interface {
    Done() <-chan struct{}       // 취소되면 닫히는 채널
    Err() error                  // 취소 이유: context.Canceled 또는 context.DeadlineExceeded (취소 전엔 nil)
    Deadline() (time.Time, bool) // 마감 시각이 있으면 반환
    Value(key any) any           // 요청 범위 값 조회
}
```

핵심은 **`Done()` 채널**이다. 08장에서 배운 "닫힌 채널에서 받으면 즉시 반환된다"는 성질을 이용한다. 채널을 닫는 것은 **기다리는 모든 고루틴에게 동시에 신호를 보내는** 방법이기 때문이다 (값을 보내면 한 명만 받지만, 닫으면 모두가 받음).

---

## 2. Context 만들기

### 루트 컨텍스트

```go
ctx := context.Background() // 최상위. 절대 취소되지 않음. main, 테스트, 서버 초기화에서 사용
ctx := context.TODO()       // "아직 뭘 넘겨야 할지 모름" 표시용. 동작은 Background 와 같음
```

HTTP 서버에서는 **`r.Context()`** 가 루트 역할을 한다. 클라이언트 연결이 끊기면 자동으로 취소된다.

### 파생 컨텍스트 — 부모로부터 만든다

```go
ctx, cancel := context.WithCancel(parent)                  // cancel() 을 호출하면 취소
ctx, cancel := context.WithTimeout(parent, 2*time.Second)  // 2초 후 자동 취소 (또는 cancel())
ctx, cancel := context.WithDeadline(parent, someTime)      // 특정 시각에 자동 취소
ctx := context.WithValue(parent, key, value)               // 값을 붙임 (취소 기능 없음)
```

컨텍스트는 **트리 구조**이다.

```
Background
   └── WithTimeout(3s)        ← 요청 전체 제한
          ├── WithCancel       ← DB 조회
          └── WithTimeout(1s)  ← 외부 API (더 짧은 제한)
```

- **부모가 취소되면 모든 자식이 취소된다.** 반대로 자식의 취소는 부모에게 영향을 주지 않는다.
- 자식은 부모보다 마감을 **늦출 수 없다** (부모가 1초면 자식에 5초를 줘도 1초에 취소됨).

### ⚠️ cancel 은 반드시 호출하자

```go
ctx, cancel := context.WithTimeout(context.Background(), time.Second)
defer cancel() // 작업이 일찍 끝나도 타이머 등 내부 자원을 해제
```

`go vet` 이 cancel 을 호출하지 않는 코드를 경고한다 (`lostcancel`). 일찍 끝났는데 cancel 을 안 하면 타임아웃 시간까지 자원이 남는다.

---

## 3. 취소 신호 받기 — select + ctx.Done()

오래 걸리는 작업은 **주기적으로, 또는 블록되는 지점마다** 취소 여부를 확인해야 한다. 컨텍스트는 **강제로 고루틴을 죽이지 않는다.** 작업하는 쪽이 협조적으로 확인하고 멈춰야 한다.

```go
func work(ctx context.Context) error {
    select {
    case <-time.After(5 * time.Second): // 실제 작업이라고 가정
        return nil
    case <-ctx.Done():                   // 취소/타임아웃되면 이쪽이 먼저 선택됨
        return ctx.Err()                 // context.Canceled 또는 context.DeadlineExceeded
    }
}

// 루프 작업이라면 매 반복마다 확인
for _, item := range items {
    if err := ctx.Err(); err != nil {
        return err
    }
    process(item)
}
```

표준 라이브러리의 `http.NewRequestWithContext`, `db.QueryContext` 등은 내부적으로 이 처리를 해준다. **그래서 ctx 를 끝까지 넘겨주기만 하면** 취소가 자동으로 전파된다.

### 에러 구분

```go
if errors.Is(err, context.DeadlineExceeded) { /* 타임아웃 → HTTP 504 등 */ }
if errors.Is(err, context.Canceled)         { /* 클라이언트가 끊음 / 명시적 취소 */ }
```

---

## 4. context 사용 규칙 (관례)

1. **함수의 첫 번째 파라미터로, 이름은 `ctx`** 로 받는다: `func Fetch(ctx context.Context, id int) (*User, error)`
2. **구조체 필드에 저장하지 말자.** 호출마다 인자로 넘길다. (요청마다 다른 수명을 가지므로)
3. **nil 컨텍스트를 넘기지 말자.** 모르겠으면 `context.TODO()`.
4. `WithValue` 는 **요청 범위의 메타데이터**(요청 ID, 인증된 사용자, 트레이싱 정보)에만 쓴다. 함수의 필수 파라미터를 숨기는 용도로 쓰면 안 된다.
5. `WithValue` 의 키는 **직접 정의한 unexported 타입**을 쓴다. `string` 을 키로 쓰면 다른 패키지와 충돌할 수 있다.

```go
type ctxKey string            // 이 패키지 전용 타입
const requestIDKey ctxKey = "requestID"

func WithRequestID(ctx context.Context, id string) context.Context {
    return context.WithValue(ctx, requestIDKey, id)
}

func RequestID(ctx context.Context) (string, bool) {
    id, ok := ctx.Value(requestIDKey).(string) // Value 는 any 를 반환 → 타입 단언 (05장)
    return id, ok
}
```

키를 숨기고 **Getter/Setter 함수만 공개**하는 것이 정석 패턴이다.

---

## 5. 고루틴 누수 방지와 context

08장의 "고루틴 누수"를 기억하나요? 여러 작업 중 **가장 빠른 하나의 결과만** 필요한 경우를 생각해 봅시다.

```go
results := make(chan string)        // ❌ 버퍼 없음
for _, f := range fns {
    go func() { results <- f() }()  // 첫 번째 결과만 받고 함수가 리턴하면,
}                                    // 나머지 고루틴은 영원히 보내지 못하고 블록 → 누수!
return <-results
```

해결책:

- 채널 버퍼를 고루틴 수만큼 주면 아무도 안 받아도 보내기가 블록되지 않는다: `make(chan string, len(fns))`
- 결과를 얻으면 `cancel()` 을 호출해 **나머지 작업에게 그만하라고** 알린다.
