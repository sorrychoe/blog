// 08-concurrency 개념 예제. 실행: go run ./08-concurrency/examples
package main

import (
	"fmt"
	"sync"
	"time"
)

func main() {
	waitGroup()
	channels()
	bufferedAndClose()
	selectDemo()
	raceAndMutex()
	workerPool()
}

func waitGroup() {
	fmt.Println("--- 고루틴 + WaitGroup ---")
	var wg sync.WaitGroup
	for i := range 3 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			time.Sleep(time.Duration(3-i) * 10 * time.Millisecond)
			fmt.Println("  고루틴", i, "완료") // 실행 순서는 보장되지 않는다
		}()
	}
	wg.Wait()
	fmt.Println("  모두 완료")
}

func channels() {
	fmt.Println("\n--- 버퍼 없는 채널 ---")
	ch := make(chan string)
	go func() {
		time.Sleep(20 * time.Millisecond)
		ch <- "작업 결과" // 받는 쪽이 받을 때까지 블록
	}()
	fmt.Println("  받기 대기 중...")
	fmt.Println("  받음:", <-ch)
}

func producer(out chan<- int) { // 보내기 전용
	for i := range 5 {
		out <- i * i
	}
	close(out) // 보내는 쪽이 닫는다
}

func bufferedAndClose() {
	fmt.Println("\n--- 버퍼 채널, close, range ---")
	buf := make(chan int, 2)
	buf <- 1
	buf <- 2 // 버퍼가 있어서 받는 고루틴 없이도 블록되지 않음
	fmt.Println("  len/cap:", len(buf), cap(buf))
	<-buf
	<-buf

	ch := make(chan int)
	go producer(ch)
	for v := range ch { // close 될 때까지
		fmt.Print("  ", v)
	}
	fmt.Println()
	v, ok := <-ch
	fmt.Println("  닫힌 채널에서 받기:", v, ok)
}

func selectDemo() {
	fmt.Println("\n--- select ---")
	fast := make(chan string)
	slow := make(chan string)
	go func() { time.Sleep(10 * time.Millisecond); fast <- "fast" }()
	go func() { time.Sleep(200 * time.Millisecond); slow <- "slow" }()

	for range 2 {
		select {
		case v := <-fast:
			fmt.Println("  받음:", v)
		case v := <-slow:
			fmt.Println("  받음:", v)
		case <-time.After(50 * time.Millisecond):
			fmt.Println("  타임아웃! (slow 는 버림)")
		}
	}

	nonBlocking := make(chan int)
	select {
	case v := <-nonBlocking:
		fmt.Println(v)
	default:
		fmt.Println("  default: 준비된 채널 없음 → 블록하지 않고 통과")
	}
}

func raceAndMutex() {
	fmt.Println("\n--- 데이터 레이스 vs Mutex ---")
	const n = 1000
	var wg sync.WaitGroup

	unsafe := 0
	for range n {
		wg.Add(1)
		go func() {
			defer wg.Done()
			unsafe++ // 레이스! (go run -race 로 실행하면 경고가 나온다)
		}()
	}
	wg.Wait()
	fmt.Println("  보호 없음:", unsafe, "(1000 이 아닐 수 있음)")

	var mu sync.Mutex
	safe := 0
	for range n {
		wg.Add(1)
		go func() {
			defer wg.Done()
			mu.Lock()
			safe++
			mu.Unlock()
		}()
	}
	wg.Wait()
	fmt.Println("  Mutex:", safe)
}

func workerPool() {
	fmt.Println("\n--- 워커 풀 ---")
	jobs := make(chan int)
	results := make(chan string)
	var wg sync.WaitGroup

	for w := 1; w <= 3; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := range jobs { // jobs 가 닫히면 루프 종료
				time.Sleep(10 * time.Millisecond)
				results <- fmt.Sprintf("worker%d: job%d", w, j)
			}
		}()
	}

	go func() {
		for j := range 6 {
			jobs <- j
		}
		close(jobs)
	}()

	go func() {
		wg.Wait()      // 모든 워커가 끝나면
		close(results) // 결과 채널을 닫아 아래 range 를 끝낸다
	}()

	for r := range results {
		fmt.Println(" ", r)
	}
}
