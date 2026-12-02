# 06. 에러 처리 — error 값, 래핑, errors.Is/As, panic/recover

> 예제 실행: `go run ./06-errors/examples`

Go에는 **try/catch 예외가 없다.** 에러는 그냥 **함수가 반환하는 값**이다. 처음엔 `if err != nil` 이 너무 많아 보이지만, "어디서 실패할 수 있는지가 코드에 전부 드러난다"는 것이 Go가 선택한 트레이드오프이다.

---

## 1. error 는 인터페이스다

```go
type error interface {
    Error() string
}
```

`Error() string` 메서드만 있으면 무엇이든 에러가 될 수 있다 (05장 암묵적 구현).

### 기본 패턴

```go
f, err := os.Open("config.json")
if err != nil {
    return fmt.Errorf("설정 로드 실패: %w", err) // 처리하거나, 문맥을 붙여 위로 전달
}
defer f.Close()
// 여기부터는 f 가 유효하다고 확신할 수 있음
```

- 에러는 **마지막 반환값**으로 둔다.
- 에러가 `nil` 이 아니면 **다른 반환값은 믿지 않는 것**이 관례이다.
- 에러 처리 후 바로 `return` 해서 **"정상 흐름은 왼쪽 들여쓰기 없이 쭉 내려가게"** 쓰는 것이 Go 스타일이다 (early return).
- 에러를 `_` 로 무시하는 것은 가능하지만, 코드 리뷰에서 반드시 지적당하는 부분이다.

---

## 2. 에러 만들기

```go
import "errors"

err1 := errors.New("something went wrong")             // 고정 메시지
err2 := fmt.Errorf("user %d not found", id)            // 형식 지정 메시지
```

에러 메시지는 **소문자로 시작하고 마침표를 찍지 않는 것**이 관례이다. 다른 에러 메시지 중간에 이어 붙여지기 때문이다: `load config: open config.json: no such file or directory`

---

## 3. 센티넬 에러 (Sentinel Error) — 미리 정의한 에러 값

호출자가 **"어떤 종류의 에러인지" 구분해서 처리**해야 할 때, 패키지 레벨 변수로 에러를 미리 만들어 둔다.

```go
var ErrNotFound = errors.New("not found")  // 관례: Err 접두사

func Find(id int) (User, error) {
    ...
    return User{}, ErrNotFound
}

// 호출자
if err == ErrNotFound { ... } // ← 이렇게 비교하면 래핑된 경우를 못 잡음. 아래 errors.Is 사용
```

표준 라이브러리 예: `io.EOF`, `sql.ErrNoRows`, `os.ErrNotExist`, `context.Canceled`

---

## 4. 에러 래핑 (Wrapping) — `%w`

에러를 위로 전달할 때 **문맥을 덧붙이면서도 원래 에러를 보존**하는 방법이다.

```go
func LoadUser(id int) error {
    _, err := Find(id)
    if err != nil {
        return fmt.Errorf("load user %d: %w", id, err) // %w = wrap
    }
    return nil
}
```

`%w` 를 쓰면 만들어진 에러가 원래 에러를 **안에 품고** 있다 (체인). `%v` 를 쓰면 메시지 문자열만 복사되고 원래 에러와의 연결이 끊어진다.

```
"load user 7: not found"
       │
       └─ Unwrap() → ErrNotFound
```

---

## 5. errors.Is 와 errors.As — 체인을 따라가며 검사

### errors.Is: "체인 안에 **이 에러 값**이 있나?"

```go
err := LoadUser(7)
err == ErrNotFound          // false! (err 는 래핑된 새 에러)
errors.Is(err, ErrNotFound) // true  (체인을 따라 Unwrap 하면서 비교)
```

**센티넬 에러 비교는 항상 `errors.Is` 를 쓰자.**

### errors.As: "체인 안에 **이 타입의 에러**가 있나? 있으면 꺼내줘"

에러에 **추가 정보(필드)** 를 담고 싶으면 커스텀 에러 타입을 만든다.

```go
type ValidationError struct {
    Field  string
    Reason string
}

func (e *ValidationError) Error() string { // 포인터 리시버로 구현하는 것이 일반적
    return fmt.Sprintf("invalid %s: %s", e.Field, e.Reason)
}

func validate(age int) error {
    if age < 0 {
        return &ValidationError{Field: "age", Reason: "must be positive"}
    }
    return nil
}

// 호출자
err := fmt.Errorf("signup: %w", validate(-1))

var ve *ValidationError         // 꺼낼 타입의 변수를 준비하고
if errors.As(err, &ve) {        // 그 변수의 "주소"를 넘긴다
    fmt.Println(ve.Field)       // "age" — 구조화된 정보에 접근
}
```

| | 비교 대상 | 용도 |
|---|---|---|
| `errors.Is(err, target)` | **값** | 센티넬 에러인지 확인 (`ErrNotFound`, `io.EOF`) |
| `errors.As(err, &target)` | **타입** | 커스텀 에러 타입을 꺼내서 필드 사용 |

> 💡 표준 라이브러리에도 커스텀 에러 타입이 많다. `strconv.Atoi` 가 실패하면 `*strconv.NumError` 를 반환하고, `os.Open` 은 `*fs.PathError` 를 반환한다. `errors.As` 로 꺼내서 어떤 입력/경로 때문에 실패했는지 알 수 있다.

### ⚠️ nil 인터페이스 함정 (05장 4절의 실전판)

```go
func check() error {
    var ve *ValidationError = nil
    // ... 검증 통과 ...
    return ve  // ❌ (type=*ValidationError, value=nil) → error 인터페이스로는 nil 이 아님!
}

if err := check(); err != nil {
    // 여기로 들어와 버린다!
}
```

**에러가 없으면 무조건 리터럴 `nil` 을 반환하자:** `return nil`

---

## 6. panic 과 recover — 정말로 예외적인 상황용

`panic` 은 **프로그램을 더 진행할 수 없는 상황**(프로그래머 실수, 불변식 위반)에 쓴다.

```go
panic("unreachable")
```

panic 이 발생하면:

1. 현재 함수 실행이 즉시 멈추고
2. **defer 된 함수들이 역순으로 실행**되면서 호출 스택을 거슬러 올라가고
3. 끝까지 아무도 막지 않으면 프로그램이 스택 트레이스와 함께 종료된다.

런타임이 자동으로 panic 을 일으키는 경우: 0으로 정수 나누기, 슬라이스 범위 초과, nil 맵에 쓰기, nil 포인터 역참조, 실패한 타입 단언(`x.(T)`).

### recover: defer 안에서 panic 을 멈춘다

```go
func safeCall(f func()) (err error) {
    defer func() {
        if r := recover(); r != nil {         // panic 중이면 panic 에 넘긴 값, 아니면 nil
            err = fmt.Errorf("recovered: %v", r) // 이름 있는 반환값을 수정 (02장 defer 규칙 ③)
        }
    }()
    f()
    return nil
}
```

- `recover()` 는 **defer 된 함수 안에서 직접 호출될 때만** 효과가 있다.
- `net/http` 서버는 핸들러에서 panic 이 나도 서버 전체가 죽지 않도록 내부적으로 recover 한다.

### 언제 panic, 언제 error?

| error 반환 | panic |
|---|---|
| 예상 가능한 실패: 파일 없음, 잘못된 입력, 네트워크 끊김 | 버그: 절대 일어나면 안 되는 상황 |
| 호출자가 처리할 수 있는 것 | 프로그램 초기화 실패 (예: 필수 설정 누락으로 `main` 에서) |
| **라이브러리 코드는 거의 항상 이쪽** | `regexp.MustCompile` 처럼 `Must` 접두사가 붙은 함수 |

**라이브러리는 panic 을 패키지 밖으로 흘려보내면 안 된다.** 실패는 error 로 알리자.
