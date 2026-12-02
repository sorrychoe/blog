// 01-basics 개념 예제. 실행: go run ./01-basics/examples
package main

import (
	"fmt"
	"strconv"
)

// 패키지 레벨 변수는 := 를 쓸 수 없고 var 로 선언한다.
var appName = "basics-demo"

// iota 로 만드는 열거형
type Color int

const (
	Red   Color = iota // 0
	Green              // 1 (위 표현식 "Color = iota" 반복)
	Blue               // 2
)

const (
	_  = iota             // 0 은 버린다
	KB = 1 << (10 * iota) // 1 << 10
	MB                    // 1 << 20
)

func main() {
	fmt.Println("==", appName, "==")

	variables()
	zeroValues()
	conversions()
	constants()
	controlFlow()
}

func variables() {
	fmt.Println("\n--- 변수 선언 ---")
	var a int = 10
	var b = 20 // 타입 추론
	c := 30    // 짧은 선언 (함수 안에서만)
	x, y := 1, 2
	x, y = y, x // 스왑
	fmt.Println(a, b, c, x, y)
	fmt.Printf("c 의 타입: %T, 3.0 의 타입: %T\n", c, 3.0)
}

func zeroValues() {
	fmt.Println("\n--- 제로 값 ---")
	var i int
	var f float64
	var s string
	var ok bool
	var p *int
	// %q 는 문자열을 따옴표로 감싸서 빈 문자열도 눈에 보이게 해준다
	fmt.Printf("int=%v float=%v string=%q bool=%v pointer=%v\n", i, f, s, ok, p)
}

func conversions() {
	fmt.Println("\n--- 형변환 ---")
	i := 42
	f := float64(i) * 1.5 // int 와 float64 는 직접 섞을 수 없다
	fmt.Println("float64(i)*1.5 =", f)
	fmt.Println("int(f) =", int(f)) // 소수점 버림

	s := strconv.Itoa(i)
	fmt.Printf("strconv.Itoa(42) = %q\n", s)
	fmt.Printf("string(rune(65)) = %q  <- 숫자 문자열이 아니라 코드포인트 65('A')\n", string(rune(65)))

	if n, err := strconv.Atoi("123abc"); err != nil {
		fmt.Println("Atoi 실패:", err)
	} else {
		fmt.Println("Atoi 성공:", n)
	}
}

func constants() {
	fmt.Println("\n--- 상수와 iota ---")
	fmt.Println("Red, Green, Blue =", Red, Green, Blue)
	fmt.Println("KB, MB =", KB, MB)
}

func controlFlow() {
	fmt.Println("\n--- for 의 여러 형태 ---")
	for i := 0; i < 3; i++ {
		fmt.Print(i, " ")
	}
	fmt.Println("<- C 스타일")

	n := 1
	for n < 100 {
		n *= 3
	}
	fmt.Println("while 스타일 결과:", n)

	for i := range 3 { // Go 1.22+
		fmt.Print(i, " ")
	}
	fmt.Println("<- 정수 range")

outer:
	for i := 0; i < 3; i++ {
		for j := 0; j < 3; j++ {
			if i*j == 2 {
				fmt.Printf("레이블 break: i=%d j=%d 에서 바깥 루프 탈출\n", i, j)
				break outer
			}
		}
	}

	fmt.Println("\n--- switch ---")
	for _, day := range []string{"토", "월", "수"} {
		switch day {
		case "토", "일":
			fmt.Println(day, "→ 주말")
		case "월":
			fmt.Println(day, "→ 월요병 (break 없이도 다음 case 로 안 넘어감)")
		default:
			fmt.Println(day, "→ 평일")
		}
	}

	temp := 28
	switch { // 조건 없는 switch = if-else 체인
	case temp >= 30:
		fmt.Println("덥다")
	case temp >= 20:
		fmt.Println("따뜻하다") // 처음 true 인 case 하나만 실행
	default:
		fmt.Println("춥다")
	}
}
