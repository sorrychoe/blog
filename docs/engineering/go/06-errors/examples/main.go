// 06-errors 개념 예제. 실행: go run ./06-errors/examples
package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
	"strconv"
)

var ErrNotFound = errors.New("not found")

type ValidationError struct {
	Field  string
	Reason string
}

func (e *ValidationError) Error() string {
	return fmt.Sprintf("invalid %s: %s", e.Field, e.Reason)
}

func find(id int) (string, error) {
	if id != 1 {
		return "", ErrNotFound
	}
	return "gopher", nil
}

func loadUser(id int) (string, error) {
	name, err := find(id)
	if err != nil {
		return "", fmt.Errorf("load user %d: %w", id, err) // 문맥 + 래핑
	}
	return name, nil
}

func validate(age int) error {
	if age < 0 {
		return &ValidationError{Field: "age", Reason: "must be positive"}
	}
	return nil // 반드시 리터럴 nil
}

// nil 인터페이스 함정 재현
func badValidate(age int) error {
	var ve *ValidationError
	if age < 0 {
		ve = &ValidationError{Field: "age", Reason: "negative"}
	}
	return ve // ❌ age 가 정상이어도 nil 이 아닌 error 가 반환된다
}

func safeCall(f func()) (err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("recovered: %v", r)
		}
	}()
	f()
	return nil
}

func main() {
	fmt.Println("--- 래핑과 errors.Is ---")
	_, err := loadUser(7)
	fmt.Println("err:", err)
	fmt.Println("err == ErrNotFound:", err == ErrNotFound)
	fmt.Println("errors.Is(err, ErrNotFound):", errors.Is(err, ErrNotFound))
	fmt.Println("errors.Unwrap(err):", errors.Unwrap(err))

	notWrapped := fmt.Errorf("load: %v", ErrNotFound) // %v 는 연결이 끊긴다
	fmt.Printf("%%v 로 만든 에러에 errors.Is: %v\n", errors.Is(notWrapped, ErrNotFound))

	fmt.Println("\n--- 커스텀 에러와 errors.As ---")
	err = fmt.Errorf("signup: %w", validate(-1))
	var ve *ValidationError
	if errors.As(err, &ve) {
		fmt.Printf("ValidationError 꺼냄: field=%s reason=%s\n", ve.Field, ve.Reason)
	}

	_, err = strconv.Atoi("12a")
	var numErr *strconv.NumError
	if errors.As(err, &numErr) {
		fmt.Printf("strconv.NumError: Func=%s Num=%q Err=%v\n", numErr.Func, numErr.Num, numErr.Err)
	}

	_, err = os.Open("/no/such/file")
	fmt.Println("errors.Is(err, fs.ErrNotExist):", errors.Is(err, fs.ErrNotExist))
	var pathErr *fs.PathError
	if errors.As(err, &pathErr) {
		fmt.Println("PathError.Path:", pathErr.Path)
	}

	fmt.Println("\n--- nil 인터페이스 함정 ---")
	fmt.Println("validate(10) == nil:", validate(10) == nil)
	fmt.Println("badValidate(10) == nil:", badValidate(10) == nil, "← 버그!")

	fmt.Println("\n--- panic / recover ---")
	fmt.Println(safeCall(func() { panic("boom") }))
	fmt.Println(safeCall(func() {
		var s []int
		_ = s[5] // 런타임 panic: index out of range
	}))
	fmt.Println(safeCall(func() {}), "← panic 이 없으면 nil")
	fmt.Println("프로그램은 계속 실행된다")
}
