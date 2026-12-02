// 05-interfaces 개념 예제. 실행: go run ./05-interfaces/examples
package main

import (
	"fmt"
	"io"
	"os"
	"sort"
	"strings"
)

type Speaker interface {
	Speak() string
}

type Dog struct{ Name string }
type Robot struct{ Model int }

// 어디에도 "implements Speaker" 라고 쓰지 않는다.
func (d Dog) Speak() string    { return d.Name + ": 멍멍" }
func (r *Robot) Speak() string { return fmt.Sprintf("RX-%d: 삐빅", r.Model) } // 포인터 리시버

// 컴파일 타임 확인
var _ Speaker = Dog{}
var _ Speaker = (*Robot)(nil)

// fmt.Stringer 구현 → fmt 가 자동으로 사용
func (d Dog) String() string { return "🐶" + d.Name }

type User struct {
	Name string
	Age  int
}

// sort.Interface 구현
type ByAge []User

func (a ByAge) Len() int           { return len(a) }
func (a ByAge) Less(i, j int) bool { return a[i].Age < a[j].Age }
func (a ByAge) Swap(i, j int)      { a[i], a[j] = a[j], a[i] }

// 인터페이스를 받는 함수: 무엇이든 io.Writer 면 된다
func greet(w io.Writer, name string) {
	fmt.Fprintf(w, "안녕, %s!\n", name)
}

func describe(v any) string {
	switch x := v.(type) {
	case nil:
		return "nil"
	case int:
		return fmt.Sprintf("int %d (x+1=%d)", x, x+1) // x 는 int 로 쓸 수 있다
	case string:
		return fmt.Sprintf("string %q", x)
	case Speaker:
		return "speaker → " + x.Speak()
	default:
		return fmt.Sprintf("unknown %T", x)
	}
}

func main() {
	fmt.Println("--- 다형성 ---")
	speakers := []Speaker{Dog{"바둑이"}, &Robot{Model: 78}}
	for _, s := range speakers {
		fmt.Println(s.Speak())
	}

	fmt.Println("\n--- Stringer ---")
	fmt.Println(Dog{"초코"}) // String() 이 자동 호출됨

	fmt.Println("\n--- io.Writer: 같은 함수, 다른 출력 대상 ---")
	greet(os.Stdout, "stdout")
	var sb strings.Builder
	greet(&sb, "builder")
	fmt.Printf("strings.Builder 에 쌓인 내용: %q\n", sb.String())

	fmt.Println("\n--- nil 인터페이스 함정 ---")
	var r *Robot = nil
	var s Speaker = r
	fmt.Println("r == nil:", r == nil)
	fmt.Println("s == nil:", s == nil, "← (type=*Robot, value=nil) 이라서 nil 이 아님")
	fmt.Printf("s 의 동적 타입: %T\n", s)

	fmt.Println("\n--- 타입 단언 ---")
	var sp Speaker = Dog{"보리"}
	if d, ok := sp.(Dog); ok {
		fmt.Println("Dog 꺼내기 성공:", d.Name)
	}
	if _, ok := sp.(*Robot); !ok {
		fmt.Println("*Robot 이 아님 (comma-ok 라 panic 없음)")
	}
	if str, ok := sp.(fmt.Stringer); ok {
		fmt.Println("Stringer 이기도 함:", str.String())
	}

	fmt.Println("\n--- 타입 스위치 ---")
	for _, v := range []any{nil, 42, "go", Dog{"콩"}, 3.14, []int{1}} {
		fmt.Println(describe(v))
	}

	fmt.Println("\n--- sort.Interface ---")
	users := []User{{"a", 30}, {"b", 20}, {"c", 25}}
	sort.Sort(ByAge(users))
	fmt.Println(users)
}
