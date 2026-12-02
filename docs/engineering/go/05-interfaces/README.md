# 05. 인터페이스 — 암묵적 구현, 타입 단언, 타입 스위치

> 예제 실행: `go run ./05-interfaces/examples`

04장에서 Go에는 상속이 없다고 했다. 그럼 "여러 타입을 같은 방식으로 다루는 것(다형성)"은 어떻게 할까? 답은 **인터페이스**이다.

---

## 1. 인터페이스 = 메서드 집합

```go
type Shape interface {
    Area() float64
    Perimeter() float64
}
```

인터페이스는 **"이런 메서드들을 가진 타입이면 무엇이든 OK"** 라는 계약이다.

### 암묵적 구현 (Implicit Implementation) — Go의 가장 독특한 점

Java는 `class Rect implements Shape` 라고 **선언**해야 하지만, Go에는 `implements` 키워드가 없다.
**필요한 메서드를 전부 갖고 있으면 자동으로 그 인터페이스를 만족한다.** (덕 타이핑의 정적 타입 버전)

```go
type Rect struct{ W, H float64 }
func (r Rect) Area() float64      { return r.W * r.H }
func (r Rect) Perimeter() float64 { return 2 * (r.W + r.H) }
// Rect 는 이제 Shape 이다. 어디에도 "Shape 를 구현한다"고 쓰지 않았다.

var s Shape = Rect{3, 4} // OK
fmt.Println(s.Area())     // 12
```

**이게 왜 좋은가?**

- **구현하는 쪽이 인터페이스를 몰라도 된다.** 남이 만든 타입(표준 라이브러리 포함)도, 메서드만 맞으면 내가 정의한 인터페이스에 넣을 수 있다.
- 그래서 Go에서는 인터페이스를 **사용하는 쪽(consumer)이 정의**하는 것이 관례이다. "나는 `Save` 메서드만 있으면 돼" → 그 자리에서 작은 인터페이스를 정의.

### 컴파일 타임 확인 트릭

암묵적이라 실수로 메서드 하나를 빠뜨려도 사용하는 곳에서야 에러가 난다. 미리 확인하고 싶으면:

```go
var _ Shape = Rect{}       // Rect 가 Shape 를 만족하지 않으면 여기서 컴파일 에러
var _ Shape = (*Circle)(nil) // 포인터 타입이 만족하는지 확인할 때
```

---

## 2. 값 리시버 vs 포인터 리시버와 인터페이스

```go
type Circle struct{ R float64 }
func (c *Circle) Area() float64 { ... }      // 포인터 리시버
func (c *Circle) Perimeter() float64 { ... }

var s Shape = &Circle{R: 1} // OK
var s2 Shape = Circle{R: 1} // 컴파일 에러! Circle 은 Shape 를 만족하지 않음 (*Circle 만 만족)
```

규칙: **포인터 리시버 메서드는 포인터 타입(`*T`)의 메서드 집합에만 들어간다.** 값 리시버 메서드는 `T` 와 `*T` 모두에 들어간다.
(04장에서 `c.Area()` 처럼 값으로도 호출됐던 건 Go가 `(&c).Area()` 로 자동 변환해 준 것이고, 인터페이스에 값을 넣을 때는 그런 변환이 없다.)

---

## 3. 작은 인터페이스가 좋은 인터페이스

Go 표준 라이브러리의 핵심 인터페이스들은 **메서드 1~2개**짜리이다.

```go
type Stringer interface { String() string }            // fmt 패키지
type Reader interface { Read(p []byte) (n int, err error) } // io 패키지
type Writer interface { Write(p []byte) (n int, err error) }
type error interface { Error() string }                 // 내장 (06장)
```

- `String()` 메서드를 정의하면 `fmt.Println` 이 자동으로 그걸 써서 출력한다.
- `io.Reader` 하나로 파일, 네트워크 연결, HTTP 바디, 문자열, 압축 스트림을 **전부 같은 코드로** 읽을 수 있다.
- 인터페이스는 **조합(임베딩)** 할 수 있다: `type ReadWriter interface { Reader; Writer }`

> "The bigger the interface, the weaker the abstraction." — Rob Pike

### 관례: "인터페이스를 받고, 구조체를 반환하라"

- 함수 **파라미터**는 필요한 최소한의 인터페이스로 받으면 유연해지고 테스트하기 쉬워진다 (가짜 구현을 넣을 수 있음).
- **반환값**은 구체 타입(구조체 포인터)으로 주면 호출자가 모든 기능을 쓸 수 있다.
- 구현이 하나뿐인데 미리 인터페이스를 만들지 말자. 필요해질 때 사용하는 쪽에서 만들면 된다.

---

## 4. 인터페이스 값의 내부 구조와 nil 함정

인터페이스 변수는 내부적으로 **(타입, 값)** 두 칸을 가진다.

```
var s Shape = Rect{3, 4}
┌──────────────┬──────────────┐
│ type: Rect   │ value: {3,4} │
└──────────────┴──────────────┘
```

- 인터페이스가 `nil` 이려면 **타입과 값이 둘 다 비어 있어야** 한다.
- 그래서 **nil 포인터를 담은 인터페이스는 nil 이 아니다!** (Go에서 가장 유명한 함정)

```go
var c *Circle = nil
var s Shape = c
fmt.Println(c == nil) // true
fmt.Println(s == nil) // false!  (type: *Circle, value: nil)
```

이 함정은 주로 에러를 반환할 때 터진다 (06장에서 다시 다룸): **에러가 없으면 구체 타입의 nil 포인터가 아니라 그냥 `nil` 을 반환하자.**

---

## 5. 빈 인터페이스 `any`

메서드가 하나도 없는 인터페이스 `interface{}` 는 **모든 타입이 만족**한다. Go 1.18부터 `any` 라는 별칭이 생겼다.

```go
var x any
x = 42
x = "hello"
x = []int{1, 2}
```

`fmt.Println(a ...any)` 가 아무 값이나 받을 수 있는 이유이다. 하지만 `any` 로 받으면 **타입 정보를 잃으므로** 꺼낼 때 타입 단언이 필요하다. 남용하지 말고, 진짜 아무 타입이나 받아야 할 때만 쓰자 (대부분은 07장의 제네릭이 더 낫다).

---

## 6. 타입 단언 (Type Assertion)

인터페이스 값 안에 들어있는 **구체 타입을 꺼낸다.**

```go
var s Shape = Rect{3, 4}

r := s.(Rect)        // s 안에 Rect 가 있다고 단언. 아니면 panic!
r, ok := s.(Rect)    // comma-ok 형태: 아니면 ok=false, r=제로 값. panic 없음 (권장)
c, ok := s.(*Circle) // ok == false

// 다른 인터페이스로도 단언 가능: "이 값이 String() 메서드도 갖고 있나?"
if str, ok := s.(fmt.Stringer); ok {
    fmt.Println(str.String())
}
```

---

## 7. 타입 스위치 (Type Switch)

여러 타입을 한 번에 분기할 때 쓴다.

```go
func describe(v any) string {
    switch x := v.(type) { // .(type) 은 switch 안에서만 쓸 수 있는 특수 문법
    case nil:
        return "nil"
    case int:
        return fmt.Sprintf("int %d", x)   // 이 case 안에서 x 의 타입은 int
    case string:
        return fmt.Sprintf("string %q", x) // 여기선 string
    case int8, int16:
        return fmt.Sprintf("%v", x)        // 여러 타입을 묶으면 x 는 원래 타입(any) 그대로
    case Shape:
        return fmt.Sprintf("area %.1f", x.Area()) // 인터페이스 타입도 case 가 될 수 있음
    default:
        return fmt.Sprintf("unknown %T", x)
    }
}
```

- case 는 **위에서부터 순서대로** 검사한다. `Rect` 는 `Shape` 이기도 하고 `fmt.Stringer` 이기도 할 수 있으니, **어떤 case 를 먼저 둘지가 결과를 바꾼다.**

---

## 8. 표준 라이브러리 인터페이스 구현해 보기: `sort.Interface`

```go
type Interface interface {
    Len() int
    Less(i, j int) bool // i 번째가 j 번째보다 앞에 와야 하면 true
    Swap(i, j int)
}
```

이 세 메서드만 구현하면 `sort.Sort(x)` 로 정렬할 수 있다. 새 타입을 슬라이스 위에 정의해서 메서드를 붙이면 된다:

```go
type ByAge []User
func (a ByAge) Len() int           { return len(a) }
func (a ByAge) Less(i, j int) bool { return a[i].Age < a[j].Age }
func (a ByAge) Swap(i, j int)      { a[i], a[j] = a[j], a[i] }

sort.Sort(ByAge(users)) // []User 를 ByAge 로 변환해서 전달
```

(요즘은 03장의 `slices.SortFunc` 가 더 간편하지만, "인터페이스 하나로 어떤 타입이든 정렬 알고리즘을 재사용한다"는 아이디어를 보여주는 고전적인 예제이다.)
