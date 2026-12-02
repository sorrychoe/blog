# 02. 함수 — 다중 반환, 가변 인자, 클로저, defer

> 예제 실행: `go run ./02-functions/examples`

---

## 1. 함수 선언 기본

```go
func 이름(파라미터 타입, ...) 반환타입 {
    ...
}

func add(a, b int) int {
    return a + b
}
```

- Go에는 **함수 오버로딩이 없다.** 같은 이름의 함수를 파라미터만 다르게 여러 개 만들 수 없다. (`AddInt`, `AddFloat` 처럼 이름을 달리하거나, 07장의 제네릭을 쓴다.)
- **기본값 파라미터(default parameter)도 없다.** 옵션이 많으면 구조체를 넘기는 방식을 쓴다.
- 파라미터는 **항상 값 복사(pass by value)** 로 전달된다. 원본을 바꾸고 싶으면 포인터(04장)를 넘길다.
  - 단, 슬라이스·맵·채널은 내부에 "데이터를 가리키는 포인터"를 갖고 있어서, 복사되더라도 같은 데이터를 바라본다(03장).

---

## 2. 다중 반환값 (Multiple Return Values)

Go 함수는 **여러 개의 값을 반환**할 수 있다. 이것이 Go 에러 처리의 기반이다.

```go
func divmod(a, b int) (int, int) {
    return a / b, a % b
}

q, r := divmod(17, 5) // q=3, r=2
_, r2 := divmod(9, 4) // 필요 없는 값은 _ 로 버림
```

### 관용구: `(결과, error)` 또는 `(결과, ok bool)`

```go
n, err := strconv.Atoi("42")
if err != nil {
    // 실패 처리
}

v, ok := someMap["key"] // ok: 키가 존재했는지
```

다른 언어의 예외(try/catch) 대신, **"실패할 수 있는 함수는 마지막 반환값으로 실패 여부를 알린다"** 가 Go의 방식이다. 호출하는 쪽에서 실패를 무시하기 어렵게 만들어 준다 (06장에서 자세히).

---

## 3. 이름 있는 반환값 (Named Return Values)

반환값에 이름을 붙이면, 그 이름이 **함수 시작 시 제로 값으로 초기화된 지역 변수**가 된다.

```go
func split(sum int) (x, y int) { // x, y 는 0 으로 초기화된 변수
    x = sum * 4 / 9
    y = sum - x
    return // "naked return": x, y 를 반환
}
```

- 반환값의 **의미를 문서화**하는 효과가 있다: `func Stat(path string) (size int64, modTime time.Time, err error)`
- 하지만 긴 함수에서 naked return(`return` 만 쓰기)은 무엇이 반환되는지 알기 어려우니 **짧은 함수에서만** 쓰는 것을 권장한다.
- 진짜 쓸모는 아래 **defer 와 결합할 때** 이다.

---

## 4. 가변 인자 함수 (Variadic)

```go
func sum(nums ...int) int { // nums 의 타입은 []int (슬라이스)
    total := 0
    for _, n := range nums {
        total += n
    }
    return total
}

sum()           // 0  (nums 는 빈 슬라이스가 아니라 nil)
sum(1, 2, 3)    // 6
xs := []int{4, 5}
sum(xs...)      // 슬라이스를 펼쳐서 전달할 때는 ... 을 뒤에 붙임
```

- 가변 인자는 **마지막 파라미터에만** 올 수 있다.
- `fmt.Println(a ...any)` 가 대표적인 가변 인자 함수이다.
- "최소 1개는 받아야 한다"를 타입으로 강제하고 싶으면 `func max(first int, rest ...int)` 처럼 첫 인자를 분리한다.

---

## 5. 함수는 일급 값 (First-class Function)

함수를 변수에 담고, 인자로 넘기고, 반환할 수 있다.

```go
var op func(int, int) int  // 함수 타입: "int 두 개를 받아 int 를 반환하는 함수"
op = add
fmt.Println(op(1, 2))      // 3

func apply(x int, f func(int) int) int { return f(x) }
apply(5, func(n int) int { return n * n }) // 익명 함수(함수 리터럴)를 바로 넘김 → 25
```

함수 타입이 길어지면 이름을 붙여 쓰기도 한다: `type Op func(int, int) int`

함수의 제로 값은 `nil` 이고, nil 함수를 호출하면 **panic** 이 발생한다.

---

## 6. 클로저 (Closure)

익명 함수는 **자신이 만들어진 곳의 바깥 변수를 "캡처"** 할 수 있다. 캡처된 변수는 복사본이 아니라 **변수 자체에 대한 참조**이므로, 함수가 반환된 후에도 살아남아 상태를 유지한다.

```go
func makeAdder(base int) func(int) int {
    return func(x int) int {
        base += x     // 바깥 변수 base 를 계속 수정
        return base
    }
}

add := makeAdder(10)
add(1) // 11
add(1) // 12  ← base 가 유지됨
other := makeAdder(0) // 새 호출 → 별도의 base 변수
other(1) // 1
```

- `makeAdder` 를 호출할 때마다 **새로운 `base` 변수**가 생기므로, 각 클로저는 독립된 상태를 가진다.
- 이를 이용해 카운터, 제너레이터, 미들웨어(11장) 등을 만든다.

> 📌 **Go 1.22 변경사항**: 예전에는 `for i := ...` 루프의 `i` 가 루프 전체에서 하나의 변수라, 루프 안 클로저들이 모두 같은 `i`(마지막 값)를 캡처하는 유명한 버그가 있었다. Go 1.22부터는 **반복마다 새 변수**가 만들어져 이 문제가 사라졌다. 오래된 코드에서 `i := i` 같은 줄을 보면 이 버그를 피하려던 흔적이다.

---

## 7. defer — 함수가 끝날 때 실행 예약

`defer` 뒤의 함수 호출은 **둘러싼 함수가 반환되기 직전**에 실행된다. 정리(cleanup) 작업에 쓴다.

```go
func readFile(path string) error {
    f, err := os.Open(path)
    if err != nil {
        return err
    }
    defer f.Close() // 아래에서 어떤 경로로 return 하든 반드시 닫힘

    // ... f 사용 ...
    return nil
}
```

Java의 `finally`, Python의 `with` 와 비슷한 역할이지만, **자원을 연 바로 다음 줄에 정리 코드를 쓸 수 있어서** 열고 닫는 짝을 한눈에 확인할 수 있다.

### defer 의 3가지 규칙 (꼭 기억)

**① 여러 개의 defer 는 LIFO(스택) 순서로 실행된다.**
```go
defer fmt.Println("1")
defer fmt.Println("2")
defer fmt.Println("3")
// 출력: 3, 2, 1
```
나중에 연 자원을 먼저 닫는 것이 자연스럽기 때문이다.

**② defer 하는 순간 인자가 평가(복사)된다.**
```go
x := 1
defer fmt.Println("x =", x) // 이 시점의 x(1)가 저장됨
x = 100
// 출력: x = 1
```
나중 값을 쓰고 싶으면 클로저로 감싼다: `defer func() { fmt.Println(x) }()` → 100

**③ defer 된 클로저는 이름 있는 반환값을 수정할 수 있다.**
```go
func double(x int) (result int) {
    defer func() { result *= 2 }() // return 이후, 실제 반환 직전에 실행
    return x  // ① result = x 가 대입되고 → ② defer 실행 (result *= 2) → ③ 반환
}
double(5) // 10
```
`return x` 는 내부적으로 "`result = x` 대입 → defer 실행 → 함수 종료" 순서로 동작한다. 실무에서는 **에러에 문맥을 덧붙이거나, panic 을 복구해서 error 로 바꿀 때**(06장) 이 성질을 쓴다.

> ⚠️ 루프 안에서 `defer` 를 쓰면 루프가 끝날 때가 아니라 **함수가 끝날 때** 실행된다. 파일 1만 개를 열면서 루프 안에서 `defer f.Close()` 하면 함수가 끝날 때까지 1만 개가 열린 채로 남는다.
