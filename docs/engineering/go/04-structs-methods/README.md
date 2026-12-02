# 04. 구조체, 포인터, 메서드, 임베딩

> 예제 실행: `go run ./04-structs-methods/examples`

Go에는 **클래스(class)도, 상속(inheritance)도 없다.** 대신 다음 세 가지를 조합한다.

- **구조체(struct)**: 데이터 묶음
- **메서드(method)**: 타입에 붙인 함수
- **임베딩(embedding)**: 다른 타입을 안에 넣어 필드·메서드를 "끌어올려" 쓰는 조합(composition)

---

## 1. 구조체 (Struct)

```go
type User struct {
    Name  string
    Age   int
    email string // 소문자 → 패키지 외부에서 접근 불가 (private)
}

u1 := User{Name: "Kim", Age: 30} // 필드 이름 지정 (권장). 빠진 필드는 제로 값
u2 := User{"Lee", 25, "a@b.c"}   // 순서대로 전부 (필드가 추가되면 깨지므로 비권장)
var u3 User                      // 모든 필드가 제로 값: {"" 0 ""}

u1.Age = 31                      // 필드 접근은 점(.)
```

- 필드 첫 글자가 **대문자면 exported(공개), 소문자면 unexported(패키지 내부 전용)** 이다. 이것이 Go의 캡슐화 수단이다.
- 구조체는 **값 타입**이다. 대입하면 모든 필드가 복사된다.
- 모든 필드가 비교 가능하면 구조체끼리 `==` 로 비교할 수 있다.

### 익명 구조체

한 번만 쓸 구조를 즉석에서 만들 때 쓴다. 테스트 케이스 테이블에서 아주 자주 본다.

```go
point := struct{ X, Y int }{1, 2}

cases := []struct {
    in   int
    want string
}{
    {1, "one"},
    {2, "two"},
}
```

### 구조체 태그 (Struct Tag)

필드 뒤 백틱(`` ` ``) 안의 메타데이터이다. 리플렉션으로 읽혀서 JSON 직렬화 등에 쓰인다 (11장).

```go
type Todo struct {
    ID    int    `json:"id"`
    Title string `json:"title"`
}
```

---

## 2. 포인터 (Pointer)

포인터는 **값이 저장된 메모리 주소**이다. C와 달리 **포인터 연산(p++)은 불가능**하므로 훨씬 안전하다.

```go
x := 10
p := &x        // & : x 의 주소를 얻음. p 의 타입은 *int
fmt.Println(*p) // * : 주소가 가리키는 값을 읽음 (역참조) → 10
*p = 20        // 가리키는 값을 수정
fmt.Println(x) // 20
```

### 왜 포인터가 필요한가?

Go는 **모든 것을 값으로 복사해서 전달**한다. 함수가 받은 구조체를 수정해도 원본은 그대로이다.

```go
func birthday(u User)  { u.Age++ } // 복사본을 수정 → 원본 그대로
func birthdayP(u *User) { u.Age++ } // 원본의 주소를 받아 수정 → 원본 변경

u := User{Age: 30}
birthday(u)   // u.Age == 30
birthdayP(&u) // u.Age == 31
```

- 구조체 포인터는 `(*u).Age` 라고 쓰지 않고 그냥 **`u.Age`** 로 써도 Go가 자동으로 역참조해 준다.
- 포인터의 제로 값은 `nil` 이다. **nil 포인터의 필드에 접근하면 panic** 이다.
- `new(T)` 는 T 의 제로 값을 만들고 그 포인터를 반환하지만, 보통은 `&User{...}` 를 더 많이 쓴다.
- 지역 변수의 주소를 반환해도 안전하다. Go 컴파일러가 알아서 힙에 할당한다(escape analysis). C처럼 댕글링 포인터가 생기지 않는다.

```go
func NewUser(name string) *User {
    return &User{Name: name} // 안전함
}
```

---

## 3. 생성자 함수 관례

Go에는 생성자 문법이 없다. 대신 **`New` + 타입이름** 함수를 만드는 관례가 있다.

```go
func NewAccount(owner string) *Account {
    return &Account{owner: owner, history: []Transaction{}}
}
```

- 제로 값으로 충분하면 생성자가 필요 없다. **초기화가 필요한 내부 필드(맵 등)가 있거나, 검증이 필요할 때** 만든다.
- unexported 필드를 가진 타입을 외부 패키지에서 올바르게 만들려면 생성자가 필요하다.

---

## 4. 메서드 (Method)

메서드는 **리시버(receiver)** 를 가진 함수이다. `func` 와 이름 사이에 `(변수 타입)` 을 쓴다.

```go
type Rect struct{ W, H float64 }

func (r Rect) Area() float64 {   // 값 리시버
    return r.W * r.H
}

func (r *Rect) Scale(f float64) { // 포인터 리시버
    r.W *= f
    r.H *= f
}

rect := Rect{W: 3, H: 4}
rect.Area()      // 12
rect.Scale(2)    // rect 가 {6, 8} 로 바뀜. Go 가 자동으로 (&rect).Scale(2) 로 바꿔 호출
```

- 리시버 이름은 `this`/`self` 대신 **타입 이름의 첫 글자 소문자**(`r`, `a`, `s`)를 쓰는 것이 관례이다.
- 같은 패키지에서 정의한 타입이면 **구조체가 아니어도** 메서드를 붙일 수 있다: `type Celsius float64; func (c Celsius) ToF() float64 {...}`

### 값 리시버 vs 포인터 리시버 — 언제 무엇을?

| | 값 리시버 `(r Rect)` | 포인터 리시버 `(r *Rect)` |
|---|---|---|
| 받는 것 | 구조체의 **복사본** | 구조체의 **주소** |
| 필드 수정 | 원본에 반영 **안 됨** | 원본에 반영 **됨** |
| 복사 비용 | 구조체가 크면 비쌈 | 주소(8바이트)만 복사 |

**판단 기준:**

1. 메서드가 **필드를 수정해야 한다** → 포인터 리시버
2. 구조체가 **크다** (필드가 많음) → 포인터 리시버
3. 구조체에 `sync.Mutex` 같은 **복사하면 안 되는 필드**가 있다 → 포인터 리시버
4. 그 외 작고 불변인 값(좌표, 색상 등) → 값 리시버
5. **한 타입의 메서드는 가능하면 한 종류로 통일**한다. 하나라도 포인터 리시버가 필요하면 전부 포인터 리시버로 맞추는 것이 일반적이다.

> ⚠️ 흔한 버그: 상태를 바꾸는 메서드를 값 리시버로 만들면, 컴파일은 되지만 **아무것도 바뀌지 않는다.**
> ```go
> func (a Account) Deposit(n int) { a.balance += n } // 복사본의 balance 만 증가 → 사라짐
> ```

---

## 5. 임베딩 (Embedding) — 상속 대신 조합

구조체 안에 **필드 이름 없이 타입만** 쓰면 임베딩이다. 임베딩된 타입의 필드와 메서드가 바깥 타입으로 **승격(promote)** 되어 직접 호출할 수 있다.

```go
type Animal struct{ Name string }
func (a *Animal) Speak() string { return a.Name + " makes a sound" }

type Dog struct {
    Animal        // 임베딩 (필드 이름 없음). 실제 필드 이름은 타입 이름인 "Animal"
    Breed string
}

d := &Dog{Animal: Animal{Name: "Rex"}, Breed: "Jindo"}
d.Name     // "Rex"          — d.Animal.Name 의 축약
d.Speak()  // "Rex makes a sound" — d.Animal.Speak() 의 축약
```

### 상속과 무엇이 다른가?

- **is-a 가 아니라 has-a** 이다. `Dog` 은 `Animal` 이 **아니다**. `Animal` 을 받는 함수에 `Dog` 을 넘길 수 없다. (다형성은 05장 인터페이스로 해결한다.)
- 바깥 타입이 같은 이름의 메서드를 정의하면 **가려진다(shadowing)**. 오버라이드처럼 보이지만, 임베딩된 `Animal` 의 다른 메서드 안에서 `Speak()` 를 호출하면 여전히 `Animal.Speak` 가 불린다. **가상 함수(virtual dispatch)가 없다.**
  ```go
  func (d *Dog) Speak() string { return d.Name + " barks" }
  d.Speak()        // "Rex barks"
  d.Animal.Speak() // "Rex makes a sound" — 가려진 원래 메서드도 여전히 호출 가능
  ```
- 같은 패키지 안이라면 임베딩된 타입의 **unexported 필드에도 접근**할 수 있다 (`d.Animal.secret` 또는 `d.secret`).
