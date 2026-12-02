// 02-functions 개념 예제. 실행: go run ./02-functions/examples
package main

import (
	"fmt"
	"strconv"
)

// 다중 반환
func divmod(a, b int) (int, int) {
	return a / b, a % b
}

// 이름 있는 반환값 + naked return
func split(sum int) (x, y int) {
	x = sum * 4 / 9
	y = sum - x
	return
}

// 가변 인자
func sum(nums ...int) int {
	total := 0
	for _, n := range nums {
		total += n
	}
	return total
}

// 함수를 인자로 받는 함수 (고차 함수)
func apply(x int, f func(int) int) int {
	return f(x)
}

// 함수 타입에 이름 붙이기
type Op func(int, int) int

// 클로저를 반환하는 함수
func makeAdder(base int) func(int) int {
	return func(x int) int {
		base += x
		return base
	}
}

// defer 가 이름 있는 반환값을 수정
func double(x int) (result int) {
	defer func() { result *= 2 }()
	return x
}

func main() {
	fmt.Println("--- 다중 반환 ---")
	q, r := divmod(17, 5)
	fmt.Println("17 / 5 =", q, "나머지", r)
	if n, err := strconv.Atoi("x"); err != nil {
		fmt.Println("(값, error) 관용구:", n, err)
	}

	fmt.Println("\n--- 이름 있는 반환값 ---")
	fmt.Println(split(17))

	fmt.Println("\n--- 가변 인자 ---")
	xs := []int{4, 5, 6}
	fmt.Println(sum(), sum(1, 2, 3), sum(xs...))

	fmt.Println("\n--- 일급 함수 ---")
	square := func(n int) int { return n * n }
	fmt.Println("apply(5, square) =", apply(5, square))
	ops := map[string]Op{
		"+": func(a, b int) int { return a + b },
		"*": func(a, b int) int { return a * b },
	}
	fmt.Println("ops[\"*\"](3, 4) =", ops["*"](3, 4))

	fmt.Println("\n--- 클로저 ---")
	add := makeAdder(10)
	fmt.Println(add(1), add(1), add(1)) // 11 12 13
	other := makeAdder(0)
	fmt.Println("독립된 클로저:", other(1))

	var funcs []func() int
	for i := 0; i < 3; i++ {
		funcs = append(funcs, func() int { return i }) // Go 1.22+: 반복마다 새 i
	}
	for _, f := range funcs {
		fmt.Print(f(), " ")
	}
	fmt.Println("<- Go 1.22 이후에는 0 1 2 (이전 버전은 3 3 3)")

	fmt.Println("\n--- defer ---")
	deferDemo()
	fmt.Println("double(5) =", double(5))
}

func deferDemo() {
	x := 1
	defer fmt.Println("defer 1: 등록 시점 x =", x) // 인자는 지금 평가됨 → 1
	defer func() {
		fmt.Println("defer 2: 클로저가 보는 x =", x) // 실행 시점 값 → 100
	}()
	defer fmt.Println("defer 3: 가장 먼저 실행됨 (LIFO)")
	x = 100
	fmt.Println("함수 본문 끝, 이제 defer 들이 역순으로 실행된다")
}
