// 03-collections 개념 예제. 실행: go run ./03-collections/examples
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
	"unicode/utf8"
)

func main() {
	arrays()
	sliceSharing()
	appendBehavior()
	nilVsEmpty()
	mapBasics()
	stringsAndRunes()
	stdlibHelpers()
}

func arrays() {
	fmt.Println("--- 배열은 값 타입 ---")
	x := [3]int{1, 2, 3}
	y := x // 전체 복사
	y[0] = 100
	fmt.Println("x =", x, "y =", y)
}

func sliceSharing() {
	fmt.Println("\n--- 슬라이싱은 배열을 공유한다 ---")
	arr := []int{0, 1, 2, 3, 4}
	sub := arr[1:3]
	fmt.Printf("sub=%v len=%d cap=%d\n", sub, len(sub), cap(sub)) // cap 은 원본 끝까지: 4
	sub[0] = 999
	fmt.Println("sub[0]=999 후 arr =", arr)

	independent := slices.Clone(arr[1:3])
	independent[0] = -1
	fmt.Println("Clone 한 것을 바꾸면 arr 는 그대로 =", arr)
}

func appendBehavior() {
	fmt.Println("\n--- append 와 cap ---")
	var s []int
	prevCap := -1
	for i := range 10 {
		s = append(s, i)
		if cap(s) != prevCap {
			fmt.Printf("len=%2d cap=%2d  (cap 부족 → 새 배열 할당)\n", len(s), cap(s))
			prevCap = cap(s)
		}
	}

	base := make([]int, 3, 10)
	t := append(base, 4) // cap 여유 → 같은 배열
	t[0] = 100
	fmt.Println("cap 여유 있을 때 base[0] =", base[0], "(t 와 공유)")

	u := []int{1, 2, 3}
	v := append(u, 4) // cap 부족 → 새 배열
	v[0] = 100
	fmt.Println("cap 부족할 때 u[0] =", u[0], "(독립)")
}

func nilVsEmpty() {
	fmt.Println("\n--- nil 슬라이스 vs 빈 슬라이스 ---")
	var a []int
	b := []int{}
	fmt.Println("a == nil:", a == nil, "len:", len(a))
	fmt.Println("b == nil:", b == nil, "len:", len(b))
	a = append(a, 1) // nil 슬라이스에도 append 가능
	fmt.Println("nil 에 append:", a)
}

func mapBasics() {
	fmt.Println("\n--- 맵 ---")
	m := map[string]int{"apple": 5, "banana": 3}
	m["cherry"] = 7
	delete(m, "banana")
	fmt.Println("없는 키 읽기:", m["nope"]) // 0
	if v, ok := m["apple"]; ok {
		fmt.Println("apple 존재:", v)
	}

	counts := map[string]int{}
	for _, w := range strings.Fields("go is fun go is fast go") {
		counts[w]++ // 없는 키는 0 에서 시작
	}
	fmt.Println("카운트:", counts) // fmt 는 출력할 때 키를 정렬해서 보여준다

	fmt.Print("range 순서는 무작위: ")
	for k := range counts {
		fmt.Print(k, " ")
	}
	fmt.Println()
	fmt.Println("정렬된 키:", slices.Sorted(maps.Keys(counts)))

	var nilMap map[string]int
	fmt.Println("nil 맵 읽기는 OK:", nilMap["x"])
	defer func() { fmt.Println("nil 맵 쓰기 → panic:", recover()) }()
	nilMap["x"] = 1
}

func stringsAndRunes() {
	fmt.Println("\n--- 문자열, byte, rune ---")
	s := "Go언어"
	fmt.Println("len(s) =", len(s), "/ 글자 수 =", utf8.RuneCountInString(s))
	fmt.Printf("s[2] = %d (바이트 하나, 글자 아님)\n", s[2])
	for i, r := range s {
		fmt.Printf("  바이트 인덱스 %d: %c\n", i, r)
	}
	runes := []rune(s)
	fmt.Println("string(runes[2:]) =", string(runes[2:]))

	var sb strings.Builder
	for i := range 3 {
		fmt.Fprintf(&sb, "[%d]", i)
	}
	fmt.Println("strings.Builder:", sb.String())
}

func stdlibHelpers() {
	fmt.Println("\n--- slices 패키지 ---")
	xs := []int{5, 2, 8, 1}
	slices.Sort(xs)
	fmt.Println("Sort:", xs, "Contains 8:", slices.Contains(xs, 8), "Index 8:", slices.Index(xs, 8))

	type pair struct {
		name  string
		score int
	}
	ps := []pair{{"bob", 80}, {"amy", 95}, {"cat", 80}}
	slices.SortFunc(ps, func(a, b pair) int {
		if a.score != b.score {
			return b.score - a.score // 점수 내림차순
		}
		return strings.Compare(a.name, b.name) // 같으면 이름 오름차순
	})
	fmt.Println("SortFunc:", ps)
}
