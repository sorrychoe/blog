# 03. 컬렉션 — 배열, 슬라이스, 맵, 문자열

> 예제 실행: `go run ./03-collections/examples`

Go의 내장 컬렉션은 **배열(array), 슬라이스(slice), 맵(map)** 세 가지뿐이다. 리스트, 셋, 큐 같은 건 이 셋으로 직접 만든다. 대신 이 셋의 동작 원리를 정확히 알아야 버그를 피할 수 있다. **이 장은 Go에서 가장 중요한 장 중 하나이다.**

---

## 1. 배열 (Array) — 크기가 타입의 일부

```go
var a [3]int            // [0 0 0]
b := [3]int{1, 2, 3}
c := [...]int{1, 2, 3}  // 크기를 컴파일러가 세어줌 → [3]int
```

- `[3]int` 와 `[4]int` 는 **서로 다른 타입**이다. 크기를 바꿀 수 없다.
- 배열은 **값 타입**이다. 대입하거나 함수에 넘기면 **전체가 복사**된다.

```go
x := [3]int{1, 2, 3}
y := x       // 전체 복사
y[0] = 100
// x 는 여전히 [1 2 3]
```

실무에서 배열을 직접 쓰는 일은 드물다. 대신 **슬라이스**를 쓴다. 배열은 슬라이스의 "실제 저장 공간"으로 이해하면 된다.

---

## 2. 슬라이스 (Slice) — 동적 배열, 그러나 "뷰(view)"

```go
s := []int{1, 2, 3}       // 크기를 안 쓰면 슬라이스
s = append(s, 4)          // [1 2 3 4]
fmt.Println(len(s), s[0]) // 4 1
```

### 슬라이스의 내부 구조 (가장 중요!)

슬라이스는 데이터를 직접 갖고 있지 않다. 내부적으로 **3개 필드를 가진 작은 구조체**이다:

```
slice header
┌─────────┬─────┬─────┐
│ pointer │ len │ cap │
└────┬────┴─────┴─────┘
     │
     ▼
underlying array: [ 1 | 2 | 3 | 4 | _ | _ ]
                    ◀──len=4──▶
                    ◀──────cap=6──────▶
```

- **pointer**: 실제 데이터가 있는 배열(underlying array)의 시작 위치
- **len**: 현재 슬라이스에 들어있는 원소 개수 (`len(s)`)
- **cap**: pointer 부터 배열 끝까지의 공간 (`cap(s)`) — append 할 여유 공간

이 구조 때문에 다음과 같은 특성이 생길다.

### ① 슬라이싱(`s[low:high]`)은 복사가 아니라 같은 배열을 공유한다

```go
arr := []int{0, 1, 2, 3, 4}
sub := arr[1:3]   // [1 2]  — 인덱스 1 이상 3 미만
sub[0] = 999
fmt.Println(arr)  // [0 999 2 3 4]  ← 원본도 바뀜!
```

`sub` 는 `arr` 의 underlying array 를 **같이 가리키는 창(window)** 일 뿐이다.

### ② append 는 cap 이 남으면 기존 배열에 쓰고, 부족하면 새 배열을 만든다

```go
s := make([]int, 3, 10) // len=3, cap=10
t := append(s, 4)       // cap 여유가 있으니 같은 배열에 씀
t[0] = 100
fmt.Println(s[0])       // 100  ← s 와 t 가 같은 배열 공유

u := []int{1, 2, 3}     // len=3, cap=3
v := append(u, 4)       // cap 부족 → 더 큰 새 배열 할당 후 복사
v[0] = 100
fmt.Println(u[0])       // 1    ← 이번엔 영향 없음
```

**같은 코드가 cap 상황에 따라 다르게 동작**하기 때문에, 다음 규칙을 반드시 지켜야 한다.

> ✅ **규칙 1**: `append` 의 결과는 **항상 다시 대입**한다: `s = append(s, x)`
> ✅ **규칙 2**: 함수가 받은 슬라이스를 **수정하지 않고 새 결과를 반환**해야 한다면, `make` 로 새 슬라이스를 만들거나 `slices.Clone` 으로 복사한 뒤 작업한다.

### ③ 함수에 슬라이스를 넘기면 헤더만 복사된다

슬라이스 헤더(포인터, len, cap)가 복사되므로, 함수 안에서 **원소를 수정하면 호출자에게도 보인다.** 하지만 함수 안에서 `append` 해서 len 이 바뀐 것은 호출자의 헤더에 반영되지 않는다. 그래서 `append` 류 함수는 결과를 반환한다.

### make 와 copy

```go
s := make([]int, 5)      // len=5, cap=5, [0 0 0 0 0]
s2 := make([]int, 0, 10) // len=0, cap=10 — 크기를 미리 알면 cap 을 지정해 재할당을 줄임

dst := make([]int, len(src))
n := copy(dst, src)      // src → dst 로 복사, 복사된 개수 반환. 독립된 복사본
```

### nil 슬라이스 vs 빈 슬라이스

```go
var a []int     // nil 슬라이스: a == nil, len 0
b := []int{}    // 빈 슬라이스: b != nil, len 0
```

둘 다 `len()`, `append`, `range` 가 똑같이 동작하므로 **보통은 구분할 필요가 없다.** 슬라이스가 비었는지는 `len(s) == 0` 으로 확인하자. (차이가 드러나는 곳: JSON 인코딩 시 nil 은 `null`, 빈 슬라이스는 `[]` — 11장에서 다시 나온다.)

### 2차원 슬라이스

```go
grid := [][]int{{1, 2}, {3, 4, 5}} // 각 행의 길이가 달라도 됨
```

---

## 3. range — 순회

```go
for i, v := range []string{"a", "b"} { } // 인덱스, 값
for i := range s { }                      // 인덱스만
for _, v := range s { }                   // 값만

for k, v := range m { }                   // 맵: 키, 값
for i, r := range "한글" { }              // 문자열: 바이트 인덱스, rune
```

⚠️ `v` 는 원소의 **복사본**이다. `v = 10` 해도 슬라이스는 바뀌지 않는다. 수정하려면 `s[i] = 10`.

---

## 4. 맵 (Map) — 해시 테이블

```go
m := map[string]int{"apple": 5, "banana": 3}
m["cherry"] = 7          // 추가/수정
delete(m, "banana")      // 삭제 (없는 키를 지워도 에러 없음)
fmt.Println(len(m))      // 2

v := m["nope"]           // 없는 키 → 값 타입의 제로 값(0) 반환. 에러/panic 아님!
v, ok := m["apple"]      // "comma ok" 관용구: ok 로 존재 여부 확인
if _, ok := m["apple"]; ok { /* 존재함 */ }
```

### 맵의 중요한 특성

1. **없는 키를 읽으면 제로 값**이 나온다. 이 덕분에 카운팅이 아주 간단하다:
   ```go
   counts := map[string]int{}
   counts["go"]++   // 키가 없으면 0 에서 시작해 1
   ```
2. **순회 순서는 무작위**이다. Go는 일부러 실행할 때마다 순서를 섞는다(순서에 의존하는 버그를 방지). 정렬된 순서가 필요하면 키를 슬라이스로 뽑아 정렬한다.
3. **nil 맵에 쓰면 panic** 이다. `var m map[string]int` 는 nil 이라 읽기는 되지만 `m["a"] = 1` 은 panic. 반드시 `make(map[string]int)` 나 `map[string]int{}` 로 초기화하자.
4. 맵도 슬라이스처럼 내부적으로 포인터를 가지므로, 함수에 넘겨서 수정하면 **호출자에게도 반영**된다.
5. 키 타입은 `==` 로 비교 가능한 타입이어야 한다 (슬라이스, 맵, 함수는 키가 될 수 없음).
6. 여러 고루틴이 동시에 쓰면 **안전하지 않다** (08장).

### Set 이 필요할 때

Go에는 Set 이 없으므로 `map[T]bool` 또는 메모리를 0바이트 쓰는 `map[T]struct{}` 를 쓴다.

```go
seen := map[int]bool{}
seen[3] = true
if seen[3] { ... }
```

---

## 5. 문자열, byte, rune

- `string` 은 **불변의 바이트 시퀀스**이고, 보통 UTF-8 로 인코딩된 텍스트를 담는다.
- `len(s)` 는 **글자 수가 아니라 바이트 수**이다. 한글 한 글자는 UTF-8 로 3바이트이다.
- `s[i]` 는 i 번째 **바이트**(`byte`)이다. 글자가 아니다.

```go
s := "Go언어"
len(s)                    // 8  (G, o = 1바이트씩 + 언, 어 = 3바이트씩)
utf8.RuneCountInString(s) // 4  (글자 수)
[]rune(s)                 // [71 111 50616 50612] — 글자(코드 포인트) 단위로 변환
string([]rune(s)[2:])     // "언어"
```

- **글자 단위로 다루려면 `[]rune` 으로 변환**하거나 `for _, r := range s` 를 쓰자. `range` 는 문자열을 rune 단위로 디코딩해 준다.
- 문자열은 불변이라 `s[0] = 'g'` 는 컴파일 에러이다. 바꾸려면 `[]byte` 나 `[]rune` 으로 변환 → 수정 → 다시 `string()` 변환.
- 루프에서 `s += "x"` 로 문자열을 계속 이어붙이면 매번 새 문자열이 생길다. 많이 이어붙일 땐 `strings.Builder` 를 쓴다.

### 자주 쓰는 strings 함수

```go
strings.ToLower("Go")              // "go"
strings.Fields(" a  b c ")         // ["a" "b" "c"] — 공백 기준 분리, 연속 공백 무시
strings.Split("a,b,c", ",")        // ["a" "b" "c"]
strings.Join([]string{"a","b"}, "-") // "a-b"
strings.Contains("golang", "lang") // true
strings.TrimSpace("  hi  ")        // "hi"
strings.FieldsFunc(s, func(r rune) bool { ... }) // 내가 정한 기준(구분자 rune)으로 분리
```

---

## 6. slices / maps 패키지 (Go 1.21+)

예전에는 정렬·검색을 직접 짜야 했지만, 이제 표준 라이브러리에 제네릭 헬퍼가 있다.

```go
import ("slices"; "maps")

slices.Sort(xs)                  // 오름차순 정렬 (제자리)
slices.Contains(xs, 3)           // 포함 여부
slices.Index(xs, 3)              // 인덱스 (없으면 -1)
slices.Equal(a, b)               // 두 슬라이스 비교 (== 로는 비교 불가!)
slices.Clone(xs)                 // 복사본
slices.Reverse(xs)               // 뒤집기 (제자리)
slices.SortFunc(xs, func(a, b T) int { ... }) // 비교 함수로 정렬. 음수/0/양수 반환
keys := slices.Sorted(maps.Keys(m))  // 맵의 키를 정렬된 슬라이스로 (Go 1.23)
```

`slices.SortFunc` 의 비교 함수는 `a` 가 앞에 와야 하면 **음수**, 같으면 **0**, 뒤에 와야 하면 **양수**를 반환한다. `cmp.Compare(a, b)` 가 이 규칙대로 값을 만들어 준다.
