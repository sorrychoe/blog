// 04-structs-methods 개념 예제. 실행: go run ./04-structs-methods/examples
package main

import "fmt"

type User struct {
	Name string
	Age  int
}

func birthday(u User)   { u.Age++ } // 복사본 수정
func birthdayP(u *User) { u.Age++ } // 원본 수정

// 생성자 함수 관례: 지역 변수의 주소를 반환해도 안전하다
func NewUser(name string, age int) *User {
	return &User{Name: name, Age: age}
}

type Rect struct{ W, H float64 }

func (r Rect) Area() float64 { return r.W * r.H }

// 포인터 리시버: 원본을 수정
func (r *Rect) Scale(f float64) {
	r.W *= f
	r.H *= f
}

// 실수로 값 리시버를 쓰면 수정이 반영되지 않는다
func (r Rect) BrokenScale(f float64) {
	r.W *= f
	r.H *= f
}

// 구조체가 아닌 타입에도 메서드를 붙일 수 있다
type Celsius float64

func (c Celsius) ToFahrenheit() float64 { return float64(c)*9/5 + 32 }

// 임베딩
type Animal struct{ Name string }

func (a *Animal) Speak() string     { return a.Name + " makes a sound" }
func (a *Animal) Introduce() string { return "I say: " + a.Speak() } // 항상 Animal.Speak 호출

type Dog struct {
	Animal
	Breed string
}

func (d *Dog) Speak() string { return d.Name + " barks" } // Animal.Speak 를 가림

func main() {
	fmt.Println("--- 구조체 ---")
	u := User{Name: "Kim", Age: 30}
	v := u // 값 복사
	v.Name = "Lee"
	fmt.Printf("%+v / %+v\n", u, v)
	fmt.Println("u == User{\"Kim\", 30}:", u == User{"Kim", 30})

	point := struct{ X, Y int }{1, 2} // 익명 구조체
	fmt.Println("익명 구조체:", point)

	fmt.Println("\n--- 포인터 ---")
	x := 10
	p := &x
	*p = 20
	fmt.Println("x =", x, "p =", p, "*p =", *p)

	birthday(u)
	fmt.Println("birthday(u) 후:", u.Age)
	birthdayP(&u)
	fmt.Println("birthdayP(&u) 후:", u.Age)
	nu := NewUser("Park", 20)
	fmt.Printf("NewUser: %+v (타입 %T)\n", *nu, nu)

	fmt.Println("\n--- 메서드 ---")
	r := Rect{W: 3, H: 4}
	fmt.Println("Area:", r.Area())
	r.BrokenScale(10)
	fmt.Println("값 리시버 BrokenScale(10) 후:", r) // 그대로
	r.Scale(2)                                 // (&r).Scale(2) 로 자동 변환
	fmt.Println("포인터 리시버 Scale(2) 후:", r)
	fmt.Println("30°C =", Celsius(30).ToFahrenheit(), "°F")

	fmt.Println("\n--- 임베딩 ---")
	d := &Dog{Animal: Animal{Name: "Rex"}, Breed: "Jindo"}
	fmt.Println(d.Name, "/", d.Breed) // 승격된 필드
	fmt.Println(d.Speak())            // Dog.Speak
	fmt.Println(d.Animal.Speak())     // 가려진 Animal.Speak
	fmt.Println(d.Introduce(), "<- 가상 함수가 없으므로 Animal.Speak 가 호출됨")
}
