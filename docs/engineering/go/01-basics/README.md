# 01. 기초 문법 — 변수, 타입, 상수, 제어문

> 예제 실행: `go run ./01-basics/examples`

이미 다른 언어(Python, Java, JavaScript 등)를 다룰 줄 안다는 전제로, **"다른 언어와 무엇이 다른가"** 에 초점을 맞춰 설명한다.

---

## 1. Go 프로그램의 기본 구조

```go
package main          // ① 이 파일이 속한 패키지. 실행 파일은 반드시 package main

import "fmt"          // ② 사용할 패키지 import

func main() {         // ③ 프로그램 시작점. 인자도 반환값도 없다
    fmt.Println("Hello, Go")
}
```

- **모든 Go 파일은 `package` 선언으로 시작한다.** 같은 폴더의 파일들은 같은 패키지여야 한다.
- `package main` + `func main()` 조합이 있어야 `go run`/`go build`로 실행 파일이 만들어진다. 그 외 패키지는 "라이브러리"이다.
- 세미콜론(`;`)은 쓰지 않는다. 컴파일러가 줄 끝에 자동으로 넣어준다.
  - 이 규칙 때문에 **여는 중괄호 `{`는 반드시 같은 줄에** 있어야 한다. 다음 줄에 쓰면 컴파일 에러이다.

### Go가 엄격하게 막는 것들 (처음에 가장 많이 당황하는 부분)

| 상황 | 다른 언어 | Go |
|---|---|---|
| 선언만 하고 안 쓰는 지역 변수 | 경고 또는 무시 | **컴파일 에러** (`declared and not used`) |
| import 하고 안 쓰는 패키지 | 경고 또는 무시 | **컴파일 에러** (`imported and not used`) |
| 서로 다른 숫자 타입끼리 연산 (`int + float64`) | 자동 변환 | **컴파일 에러** — 명시적으로 변환해야 함 |
| 코드 스타일 | 팀마다 다름 | `gofmt`가 단 하나의 스타일로 강제 (탭 들여쓰기 등) |

"쓰지 않는 코드는 버그의 씨앗"이라는 철학이다. 값을 일부러 버리고 싶으면 **빈 식별자 `_`** 에 할당한다.

```go
_, err := doSomething() // 첫 번째 반환값은 필요 없음
```

---

## 2. 변수 선언

Go에는 변수를 선언하는 방법이 세 가지 있다.

```go
var a int = 10   // ① 정석: var 이름 타입 = 값
var b = 20       // ② 타입 생략: 오른쪽 값을 보고 타입 추론 (int)
c := 30          // ③ 짧은 선언: 함수 안에서만 사용 가능. 가장 많이 씀
```

- **타입이 변수 이름 뒤에 온다** (`int a`가 아니라 `a int`). 처음엔 어색하지만, 복잡한 타입(함수 타입 등)을 읽을 때 왼쪽→오른쪽으로 자연스럽게 읽히도록 설계되었다.
- `:=` 는 **선언 + 할당**이다. 이미 선언된 변수에 다시 값을 넣을 땐 `=` 를 쓴다.
  - 단, `a, err := f()` 처럼 왼쪽에 **새 변수가 하나라도 있으면** `:=` 를 쓸 수 있고, 기존 변수(`err`)는 재할당된다.
- 패키지 레벨(함수 밖)에서는 `:=` 를 쓸 수 없고 `var` 를 써야 한다.

여러 개를 묶어서 선언할 수도 있다.

```go
var (
    name string = "gopher"
    age  int    = 13
)
x, y := 1, 2
x, y = y, x // 스왑. 임시 변수 필요 없음
```

### 제로 값(Zero Value) — Go의 핵심 개념

Go에는 **"초기화되지 않은 변수"가 없다.** 값을 주지 않고 선언하면 타입별 "제로 값"이 자동으로 들어간다.

| 타입 | 제로 값 |
|---|---|
| `int`, `float64` 등 숫자 | `0` |
| `bool` | `false` |
| `string` | `""` (빈 문자열, null 아님!) |
| 포인터, 슬라이스, 맵, 채널, 함수, 인터페이스 | `nil` |
| 구조체 | 모든 필드가 각자의 제로 값 |

```go
var count int      // 0
var name string    // ""
var ok bool        // false
```

Java의 `null` 문자열이나 JavaScript의 `undefined` 같은 상태가 기본 타입에는 존재하지 않으므로, `if name == ""` 처럼 간단히 체크할 수 있다. Go 라이브러리들은 **"제로 값이 바로 쓸 수 있는 유효한 상태"** 가 되도록 설계하는 경우가 많다 (예: `sync.Mutex`, `bytes.Buffer`는 선언만 하면 바로 사용 가능).

---

## 3. 기본 타입

| 분류 | 타입 | 설명 |
|---|---|---|
| 정수 | `int`, `int8`, `int16`, `int32`, `int64` | `int`는 플랫폼에 따라 32/64비트. 보통 그냥 `int` 사용 |
| 부호 없는 정수 | `uint`, `uint8`(=`byte`), ... `uint64` | |
| 실수 | `float32`, `float64` | 보통 `float64` 사용 |
| 문자열 | `string` | **불변(immutable)** UTF-8 바이트 시퀀스 |
| 문자 | `rune` (=`int32`) | 유니코드 코드 포인트 1개. `'가'` 처럼 작은따옴표 |
| 바이트 | `byte` (=`uint8`) | |
| 불리언 | `bool` | `true`/`false`. 숫자 0/1과 호환되지 않음 |

### 명시적 형변환만 존재

```go
i := 42
f := float64(i)   // int → float64. 반드시 타입(값) 형태로 변환
u := uint(f)

// var sum = i + f  // 컴파일 에러! mismatched types int and float64
```

문자열과 숫자 간 변환은 형변환이 아니라 **`strconv` 패키지**를 쓴다.

```go
s := strconv.Itoa(42)        // int → "42"
n, err := strconv.Atoi("42") // "42" → 42 (실패할 수 있으므로 error도 반환)
// string(65) 은 "65"가 아니라 "A" 가 된다! (코드 포인트 65 = 'A') — 흔한 실수
```

---

## 4. 상수와 iota

```go
const Pi = 3.14159
const (
    StatusOK       = 200
    StatusNotFound = 404
)
```

상수는 컴파일 타임에 결정되는 값이다. 숫자 상수는 **"타입 없는 상수(untyped constant)"** 로, 사용되는 곳에 맞춰 유연하게 타입이 정해진다.

### iota — 열거형(enum) 만들기

Go에는 `enum` 키워드가 없다. 대신 `const` 블록 안에서 **`iota`** 를 쓴다. `iota`는 const 블록 안에서 **0부터 시작해 줄마다 1씩 증가**하는 값이다.

```go
type Weekday int     // 새로운 타입 정의 (내부는 int)

const (
    Sunday Weekday = iota // 0
    Monday                // 1  (위의 "Weekday = iota" 표현식이 자동 반복됨)
    Tuesday               // 2
    // ...
)
```

- 두 번째 줄부터 표현식을 생략하면 **바로 위 표현식이 반복**되고 `iota`만 증가한다.
- `type Weekday int` 처럼 새 타입을 만들면 `Weekday`와 그냥 `int`는 **다른 타입**이 되어, 실수로 아무 정수나 넘기는 것을 컴파일러가 막아준다.

응용 예:

```go
const (
    _  = iota             // 0은 버림
    KB = 1 << (10 * iota) // 1 << 10 = 1024
    MB                    // 1 << 20
    GB                    // 1 << 30
)
```

---

## 5. 제어문

### if — 괄호 없음, 중괄호 필수, 초기화 구문 가능

```go
if x > 10 {
    // ...
} else if x > 5 {
    // ...
} else {
    // ...
}

// 초기화 구문: 여기서 선언한 변수는 if/else 블록 안에서만 유효
if n, err := strconv.Atoi("123"); err == nil {
    fmt.Println(n)
}
// 여기서 n, err 는 존재하지 않음
```

초기화 구문은 Go 코드에서 **에러 처리할 때 아주 자주** 보는 패턴이다. 변수의 스코프를 최소한으로 줄여준다.

### for — Go의 유일한 반복문

Go에는 `while`, `do-while`이 없다. **`for` 하나로 모든 반복**을 표현한다.

```go
// ① C 스타일
for i := 0; i < 5; i++ { }

// ② while 스타일 (조건만)
for n < 100 { n *= 2 }

// ③ 무한 루프
for {
    if done { break }
}

// ④ range: 컬렉션 순회 (03장에서 자세히)
for i, v := range []string{"a", "b"} { }

// ⑤ Go 1.22+: 정수 range
for i := range 5 { // 0,1,2,3,4
}
```

- `i++` 는 **문장(statement)이지 표현식이 아니다.** `x := i++` 같은 코드는 불가능하고, `++i` 도 없다.
- `break`, `continue` 는 다른 언어와 같고, 중첩 루프를 빠져나갈 땐 **레이블**을 쓴다: `outer: for ... { for ... { break outer } }`

### switch — break가 필요 없다

```go
switch day {
case "토", "일":            // 여러 값을 쉼표로
    fmt.Println("주말")
case "월":
    fmt.Println("월요병")
    fallthrough             // 명시적으로 써야만 다음 case로 넘어감 (거의 안 씀)
default:
    fmt.Println("평일")
}
```

- **각 case는 자동으로 break 된다.** C/Java처럼 `break`를 빼먹어서 생기는 버그가 원천적으로 없다.
- case에 상수뿐 아니라 **아무 표현식**이나 올 수 있다.
- **조건 없는 switch** 는 길어진 if-else 체인을 깔끔하게 대체한다:

```go
switch {
case score >= 90:
    return "A"
case score >= 80:
    return "B"
default:
    return "F"
}
```

위에서부터 차례로 검사해서 **처음 true인 case 하나만** 실행한다.

---

## 6. 함수 맛보기 (자세한 건 02장)

실습을 위해 최소한만 알아둡시다.

```go
func add(a int, b int) int { // 파라미터 타입은 이름 뒤, 반환 타입은 괄호 뒤
    return a + b
}
func add2(a, b int) int { return a + b } // 같은 타입이면 묶어서 쓸 수 있음
```

**대문자로 시작하는 이름은 패키지 외부로 공개(exported)** 되고, 소문자는 패키지 내부 전용이다. `public`/`private` 키워드 대신 이름의 첫 글자로 구분한다. (`fmt.Println`의 `P`가 대문자인 이유)

---

## 7. fmt 출력 동사 (자주 쓰는 것)

| 동사 | 의미 | 예 |
|---|---|---|
| `%v` | 기본 형식 | `fmt.Printf("%v", x)` |
| `%+v` | 구조체 필드 이름 포함 | `{Name:gopher Age:13}` |
| `%T` | 타입 | `int`, `string` |
| `%d` | 정수 | `42` |
| `%s` | 문자열 | `hello` |
| `%q` | 따옴표 붙인 문자열 | `"hello"` |
| `%f`, `%.2f` | 실수 | `3.14` |

- `fmt.Println(a, b)`: 공백으로 구분해 출력 후 줄바꿈
- `fmt.Printf(format, ...)`: 형식 지정 출력 (줄바꿈 없음, `\n` 직접)
- `fmt.Sprintf(format, ...)`: 출력하지 않고 **문자열로 반환**
