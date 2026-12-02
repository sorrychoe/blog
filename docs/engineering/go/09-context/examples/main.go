// 09-context 개념 예제. 실행: go run ./09-context/examples
package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// 취소를 존중하는 작업
func work(ctx context.Context, name string, d time.Duration) error {
	select {
	case <-time.After(d):
		fmt.Printf("  [%s] 완료 (%v)\n", name, d)
		return nil
	case <-ctx.Done():
		fmt.Printf("  [%s] 중단: %v\n", name, ctx.Err())
		return ctx.Err()
	}
}

type ctxKey string

const userKey ctxKey = "user"

func handler(ctx context.Context) {
	user, ok := ctx.Value(userKey).(string)
	fmt.Println("  ctx 에서 꺼낸 user:", user, ok)
	_, ok = ctx.Value("user").(string) // 키 타입이 다르면(string ≠ ctxKey) 찾지 못한다
	fmt.Println("  string 키로 조회:", ok)
}

func main() {
	fmt.Println("--- WithCancel ---")
	ctx, cancel := context.WithCancel(context.Background())
	go func() {
		time.Sleep(30 * time.Millisecond)
		fmt.Println("  cancel() 호출")
		cancel()
	}()
	_ = work(ctx, "long-job", time.Second)

	fmt.Println("\n--- WithTimeout ---")
	ctx, cancel = context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()
	err := work(ctx, "slow", 200*time.Millisecond)
	fmt.Println("  errors.Is(err, context.DeadlineExceeded):", errors.Is(err, context.DeadlineExceeded))

	fmt.Println("\n--- 부모 취소는 자식에게 전파 ---")
	parent, cancelParent := context.WithCancel(context.Background())
	child1, cancel1 := context.WithTimeout(parent, time.Second)
	defer cancel1()
	child2, cancel2 := context.WithCancel(parent)
	defer cancel2()

	var wg sync.WaitGroup
	for name, c := range map[string]context.Context{"child1": child1, "child2": child2} {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_ = work(c, name, time.Second)
		}()
	}
	time.Sleep(20 * time.Millisecond)
	fmt.Println("  부모 cancel")
	cancelParent()
	wg.Wait()

	fmt.Println("\n--- 자식은 부모보다 마감을 늦출 수 없다 ---")
	short, c1 := context.WithTimeout(context.Background(), 30*time.Millisecond)
	defer c1()
	long, c2 := context.WithTimeout(short, 10*time.Second)
	defer c2()
	dl, _ := long.Deadline()
	fmt.Printf("  자식 마감까지 남은 시간: 약 %v\n", time.Until(dl).Round(10*time.Millisecond))

	fmt.Println("\n--- WithValue ---")
	handler(context.WithValue(context.Background(), userKey, "gopher"))
}
