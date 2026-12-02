# 07. 제네릭 (Generics) — 타입 파라미터와 제약

> 예제 실행: `go run ./07-generics/examples`

Go 1.18 에서 추가되었다. 그 전에는 "int 슬라이스의 최댓값", "float64 슬라이스의 최댓값"을 각각 따로 만들거나, `any` 로 받고 타입 단언을 해야 했다.

---

## 1. 제네릭 함수

```go
func Max[T int | float64](a, b T) T {
    if a > b {
        return a
    }
    return b
}

Max(3, 7)          // T 는 int 로 추론 → 7
Max(2.5, 1.0)      // T 는 float64 로 추론 → 2.5
Max[float64](3, 7) // 명시적으로 지정도 가능
// Max("a", "b")   // 컴파일 에러: string 은 int | float64 를 만족하지 않음
```

- 함수 이름 뒤 **대괄호 `[T 제약]`** 에 타입 파라미터를 선언한다.
- 호출할 때 보통 **타입을 추론**해 주므로 `[int]` 를 생략할 수 있다.
- `T` 에 들어갈 수 있는 타입은 **제약(constraint)** 이 결정한다.

### any 와의 차이

```go
func MaxAny(a, b any) any        // 반환값을 쓰려면 매번 타입 단언 필요. a > b 도 못 씀
func Max[T cmp.Ordered](a, b T) T // 컴파일 타임에 타입이 결정됨. 단언 불필요. 타입 안전
```

---

## 2. 제약 (Constraint) — 인터페이스로 표현

제약은 **인터페이스 문법**으로 쓴다. 다만 메서드뿐 아니라 **타입 집합(type set)** 을 나열할 수 있다.

```go
type Number interface {
    ~int | ~int64 | ~float64
}

func Sum[T Number](xs []T) T {
    var total T // T 의 제로 값
    for _, x := range xs {
        total += x // Number 의 모든 타입이 + 를 지원하므로 OK
    }
    return total
}
```

### `~` (틸드)의 의미

`~int` 는 **"기반 타입(underlying type)이 int 인 모든 타입"** 이다.

```go
type Celsius float64  // 기반 타입은 float64

type A interface { float64 }  // 정확히 float64 만
type B interface { ~float64 } // float64, Celsius, 그 외 float64 기반 타입 전부

Sum([]Celsius{1.5, 2.5}) // Number 에 ~float64 가 있으므로 OK. 결과 타입도 Celsius
```

`~` 를 빼먹으면 사용자 정의 타입을 못 넣어서 불편해지므로, 숫자 제약에는 보통 `~` 를 붙인다.

### 자주 쓰는 내장/표준 제약

| 제약 | 의미 | 쓸 수 있는 연산 |
|---|---|---|
| `any` | 모든 타입 | 대입, 전달 정도만 |
| `comparable` (내장) | `==`, `!=` 비교 가능한 타입 | `==`, 맵의 키로 사용 |
| `cmp.Ordered` (표준) | 정수, 실수, 문자열 (전부 `~` 포함) | `<`, `>`, `<=`, `>=` |

**제약이 허용하는 연산만** 쓸 수 있다는 점이 핵심이다. `[T any]` 인데 `a < b` 를 쓰면 컴파일 에러이다 (모든 타입이 `<` 를 지원하지는 않으니까).

### 메서드를 요구하는 제약

```go
func JoinAll[T fmt.Stringer](xs []T) string {
    // T 는 String() 메서드를 반드시 가짐
}
```

---

## 3. 여러 타입 파라미터

```go
func Map[T, U any](xs []T, f func(T) U) []U {
    out := make([]U, 0, len(xs))
    for _, x := range xs {
        out = append(out, f(x))
    }
    return out
}

Map([]int{1, 2, 3}, strconv.Itoa)                     // []string{"1","2","3"}  T=int, U=string
Map([]string{"a", "bb"}, func(s string) int { return len(s) }) // []int{1, 2}
```

---

## 4. 제네릭 타입

구조체도 타입 파라미터를 가질 수 있다.

```go
type Stack[T any] struct {
    items []T
}

func (s *Stack[T]) Push(v T) {      // 메서드에서는 리시버에 [T] 를 다시 씀
    s.items = append(s.items, v)
}

func (s *Stack[T]) Pop() (T, bool) {
    if len(s.items) == 0 {
        var zero T                  // "T 의 제로 값"을 만드는 관용구
        return zero, false
    }
    v := s.items[len(s.items)-1]
    s.items = s.items[:len(s.items)-1]
    return v, true
}

var s Stack[int] // 사용할 때는 타입을 지정. 제로 값 그대로 사용 가능 (items 가 nil 이어도 append OK)
s.Push(1)
```

- ⚠️ **메서드는 자기만의 타입 파라미터를 가질 수 없다.** `func (s *Stack[T]) Map[U any](...)` 는 불가능하다. 이런 건 일반 함수로 만든다: `func MapStack[T, U any](s *Stack[T], ...)`
- `var zero T` 는 T 가 무엇이든 제로 값을 얻는 표준 방법이다. (`*new(T)` 도 같은 뜻)

---

## 5. 언제 제네릭을 쓸까?

**쓰면 좋은 곳:**

- 컬렉션을 다루는 범용 함수: `Map`, `Filter`, `Contains`, `Max` (표준 `slices`, `maps` 패키지가 이렇게 만들어짐)
- 범용 자료구조: 스택, 큐, 집합, 캐시
- 같은 로직이 **타입만 다르게** 반복될 때

**쓰지 말아야 할 곳:**

- 메서드 호출만 필요하다면 그냥 **인터페이스**를 쓰자. `func Draw[T Shape](s T)` 보다 `func Draw(s Shape)` 가 단순하다.
- 타입마다 동작이 달라야 한다면 제네릭이 아니다 (타입 스위치나 인터페이스).
- "나중에 다른 타입에도 쓸 수 있을 것 같아서" 미리 제네릭으로 만들지 말자. 두 번째 사용처가 생겼을 때 바꿔도 늦지 않다.
