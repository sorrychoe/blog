// 07-generics 개념 예제. 실행: go run ./07-generics/examples
package main

import (
	"cmp"
	"fmt"
	"slices"
	"strconv"
	"strings"
)

// 타입 집합을 직접 나열한 제약
func MaxSimple[T int | float64](a, b T) T {
	if a > b {
		return a
	}
	return b
}

// 표준 제약 cmp.Ordered
func Clamp[T cmp.Ordered](v, lo, hi T) T {
	return min(max(v, lo), hi)
}

// ~ 를 포함한 사용자 정의 제약
type Number interface {
	~int | ~int64 | ~float64
}

func Sum[T Number](xs []T) T {
	var total T
	for _, x := range xs {
		total += x
	}
	return total
}

type Celsius float64

// comparable: == 를 쓸 수 있는 타입
func IndexOf[T comparable](xs []T, target T) int {
	for i, x := range xs {
		if x == target {
			return i
		}
	}
	return -1
}

// 메서드를 요구하는 제약
func JoinAll[T fmt.Stringer](xs []T, sep string) string {
	parts := make([]string, len(xs))
	for i, x := range xs {
		parts[i] = x.String()
	}
	return strings.Join(parts, sep)
}

func (c Celsius) String() string { return strconv.FormatFloat(float64(c), 'f', 1, 64) + "°C" }

// 여러 타입 파라미터
func Map[T, U any](xs []T, f func(T) U) []U {
	out := make([]U, 0, len(xs))
	for _, x := range xs {
		out = append(out, f(x))
	}
	return out
}

// 제네릭 타입
type Pair[K comparable, V any] struct {
	Key K
	Val V
}

func (p Pair[K, V]) String() string { return fmt.Sprintf("%v=%v", p.Key, p.Val) }

type Queue[T any] struct{ items []T }

func (q *Queue[T]) Enqueue(v T) { q.items = append(q.items, v) }
func (q *Queue[T]) Dequeue() (T, bool) {
	if len(q.items) == 0 {
		var zero T
		return zero, false
	}
	v := q.items[0]
	q.items = q.items[1:]
	return v, true
}

func main() {
	fmt.Println("--- 제네릭 함수 ---")
	fmt.Println(MaxSimple(3, 7), MaxSimple(2.5, 1.0), MaxSimple[float64](3, 7))
	fmt.Println("Clamp:", Clamp(15, 0, 10), Clamp("m", "a", "k"))

	fmt.Println("\n--- ~ 제약 ---")
	fmt.Println("Sum ints:", Sum([]int{1, 2, 3}))
	temps := []Celsius{20.5, 21.5}
	total := Sum(temps) // 결과 타입도 Celsius
	fmt.Printf("Sum Celsius: %v (타입 %T)\n", total, total)

	fmt.Println("\n--- comparable / Stringer 제약 ---")
	fmt.Println("IndexOf:", IndexOf([]string{"a", "b", "c"}, "c"))
	fmt.Println("JoinAll:", JoinAll(temps, ", "))

	fmt.Println("\n--- 여러 타입 파라미터 ---")
	fmt.Printf("%q\n", Map([]int{1, 2, 3}, strconv.Itoa))
	fmt.Println(Map([]string{"go", "rust"}, func(s string) int { return len(s) }))

	fmt.Println("\n--- 제네릭 타입 ---")
	p := Pair[string, int]{"age", 30}
	fmt.Println(p)
	var q Queue[string] // 제로 값 그대로 사용
	q.Enqueue("first")
	q.Enqueue("second")
	v, ok := q.Dequeue()
	fmt.Println("Dequeue:", v, ok)

	fmt.Println("\n--- 표준 라이브러리도 제네릭 ---")
	fmt.Println("slices.Max:", slices.Max([]float64{1.5, 9.2, 3}))
	fmt.Println("slices.Contains:", slices.Contains([]string{"x", "y"}, "y"))
}
