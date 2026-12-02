// 10-packages-testing 개념 예제. 실행: go run ./10-packages-testing/examples
//
// 다른 디렉터리의 패키지를 import 해서 쓰는 방법을 보여준다.
// import 경로 = go.mod 의 module 경로("golang-bootcamp") + 디렉터리 경로.
package main

import (
	"fmt"

	"golang-bootcamp/10-packages-testing/examples/textutil"
)

func main() {
	fmt.Println("exported 함수 사용:", textutil.Slugify("Hello, Go Modules!"))

	// 소문자로 시작하는 이름은 다른 패키지에서 접근할 수 없다:
	// textutil.isSlugRune('a') // 컴파일 에러: not exported

	fmt.Println(`
이 장의 핵심은 테스트입니다. 실습 디렉터리에서 다음 명령을 직접 실행해 보세요:

  go test -v ./10-packages-testing/exercises/02-table-test                   # 테스트 실행
  go test -v ./10-packages-testing/exercises/02-table-test -run TestSlugify/korean  # 서브테스트 하나만
  go test -cover ./10-packages-testing/exercises/03-find-bug                 # 커버리지
  go test -bench=. -benchmem ./10-packages-testing/exercises/06-benchmark    # 벤치마크
  go vet ./...                                                               # 정적 분석`)
}
