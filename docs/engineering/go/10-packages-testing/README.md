# 10. 패키지, 모듈, 테스트

> 예제 실행: `go run ./10-packages-testing/examples`

지금까지는 각 실습 파일 안의 검사 코드로 정답을 확인했다면, 이 장에서는 Go 의 표준 방식인 **테스트 파일을 직접 작성**한다. 그리고 Go 코드가 어떻게 패키지와 모듈로 조직되는지 정리한다.

---

## 1. 모듈 (Module)

**모듈 = 버전 관리되는 패키지들의 묶음 = 보통 하나의 Git 저장소.** 루트에 `go.mod` 파일이 있다.

```bash
go mod init github.com/yourname/myapp   # go.mod 생성
```

예제 코드의 `go.mod`:
```
module golang-bootcamp   ← 모듈 경로. import 경로의 접두사가 됨

go 1.23.0                ← 필요한 최소 Go 버전
```

외부 라이브러리를 쓰면 `require` 블록이 추가된다.

```bash
go get github.com/google/uuid@latest   # 의존성 추가 (go.mod, go.sum 갱신)
go mod tidy                            # 코드에서 실제 import 하는 것만 남기고 정리
```

- `go.sum` 은 의존성의 **체크섬**이다. 변조 방지용이며 git 에 함께 커밋한다.
- Node 의 `node_modules` 같은 폴더가 프로젝트 안에 생기지 않는다. 다운로드한 모듈은 `$GOPATH/pkg/mod` 에 공유 캐시로 저장된다.

---

## 2. 패키지 (Package)

**패키지 = 한 디렉터리 안의 `.go` 파일들.** 같은 디렉터리의 파일은 모두 같은 `package` 이름을 가져야 하고, 서로의 이름(소문자 포함)에 자유롭게 접근한다.

```
golang-bootcamp/                  ← 모듈 루트 (go.mod)
├── 10-packages-testing/
│   └── examples/
│       ├── main.go               package main
│       └── textutil/             ← import "golang-bootcamp/10-packages-testing/examples/textutil"
│           └── textutil.go          package textutil
```

- **import 경로 = 모듈 경로 + 디렉터리 경로.** 패키지 이름은 파일 안의 `package xxx` 선언이 결정하며, 관례상 디렉터리 이름의 마지막 부분과 같게 짓는다.
- 패키지 이름은 **짧은 소문자 한 단어**: `http`, `strings`, `user`. `utils`, `common` 같은 이름은 무엇을 하는지 알 수 없어 비권장.
- **순환 import 는 금지**이다. A 가 B 를 import 하고 B 가 A 를 import 하면 컴파일 에러이다. 공통 부분을 제3의 패키지로 빼자.

### 공개 범위 (Visibility)

| 첫 글자 | 범위 |
|---|---|
| 대문자 `Slugify`, `User`, `MaxSize` | **exported**: 다른 패키지에서 `textutil.Slugify` 로 사용 가능 |
| 소문자 `helper`, `user`, `maxSize` | **unexported**: 같은 패키지 안에서만 |

### internal 디렉터리

`internal/` 아래의 패키지는 **그 부모 디렉터리 트리 안에서만** import 할 수 있다. 외부에 공개하고 싶지 않은 구현을 숨길 때 쓴다.

```
myapp/
├── internal/db/     ← myapp/... 에서만 import 가능
└── cmd/server/      ← 실행 파일 (package main)
```

### 일반적인 프로젝트 레이아웃

```
myapp/
├── go.mod
├── cmd/
│   └── server/main.go   ← 실행 파일 진입점. 여러 개 가능 (cmd/cli, cmd/worker...)
├── internal/
│   ├── user/            ← 도메인별 패키지
│   └── storage/
└── README.md
```

처음부터 디렉터리를 많이 나누지 말자. **작은 프로젝트는 루트에 `main.go` 하나로 시작**해도 충분하다.

### init 함수

`func init()` 은 패키지가 로드될 때 `main` 보다 먼저 자동 실행된다. 숨겨진 부수효과를 만들기 쉬워 **최소한으로만** 쓴다.

---

## 3. 자주 쓰는 go 명령

| 명령 | 설명 |
|---|---|
| `go run ./path` | 컴파일 후 바로 실행 |
| `go build ./...` | 전체 컴파일 (`./...` = 현재 디렉터리 아래 모든 패키지) |
| `go test ./...` | 전체 테스트 |
| `go vet ./...` | 흔한 실수 정적 분석 (Printf 형식 불일치, cancel 누락 등) |
| `gofmt -w .` / `go fmt ./...` | 코드 포맷팅 (에디터에서 저장 시 자동 실행되게 설정 권장) |
| `go doc strings.Fields` | 문서 보기 |
| `go mod tidy` | 의존성 정리 |

---

## 4. 테스트 기초

Go 는 **표준 라이브러리 `testing` 과 `go test` 명령만으로** 테스트를 한다. 별도 프레임워크(JUnit, pytest)가 필요 없다.

### 규칙

1. 파일 이름이 **`_test.go`** 로 끝나야 한다. (빌드 시 제외되고 `go test` 때만 컴파일)
2. 함수 이름은 **`Test` + 대문자로 시작하는 이름**, 파라미터는 `t *testing.T`.
3. 보통 테스트 대상과 **같은 패키지**에 둔다 (unexported 함수도 테스트 가능).
   - `package textutil_test` 처럼 `_test` 접미사를 붙이면 **외부 사용자 관점**에서 exported API 만 테스트한다.

```go
// textutil_test.go
package textutil

import "testing"

func TestSlugify(t *testing.T) {
    got := Slugify("Hello World")
    want := "hello-world"
    if got != want {
        t.Errorf("Slugify(%q) = %q, want %q", "Hello World", got, want)
    }
}
```

assert 함수가 없다. **그냥 `if` 로 비교하고 실패를 보고**한다. 메시지는 `함수(입력) = 실제값, want 기대값` 형식이 관례이다.

### 실패 보고 함수

| 함수 | 동작 |
|---|---|
| `t.Errorf(...)` / `t.Error(...)` | 실패로 기록하고 **계속 진행** (여러 문제를 한 번에 보기 위해) |
| `t.Fatalf(...)` / `t.Fatal(...)` | 실패로 기록하고 **이 테스트 함수를 즉시 중단** (이후 코드가 의미 없을 때. 예: nil 이라 다음 줄에서 panic 날 때) |
| `t.Logf(...)` | 로그 (`-v` 또는 실패 시에만 보임) |
| `t.Skip(...)` | 테스트 건너뛰기 |

### 실행 옵션

```bash
go test ./...                      # 전체
go test -v ./10-packages-testing/examples/textutil          # 자세히 (각 테스트 이름과 결과)
go test -run TestSlugify ./...     # 이름이 정규식에 맞는 테스트만
go test -run 'TestParseKV/empty' ./...     # 특정 서브테스트만
go test -cover ./...               # 커버리지 %
go test -coverprofile=c.out ./... && go tool cover -html=c.out  # 커버리지를 브라우저로
go test -race ./...                # 레이스 디텍터 (08장)
go test -count=1 ./...             # 캐시 무시하고 다시 실행
```

---

## 5. 테이블 주도 테스트 (Table-Driven Test) — Go 의 표준 스타일

Go 프로젝트에서 가장 흔히 보는 테스트 형태이다.

```go
func TestSlugify(t *testing.T) {
    tests := []struct {
        name string // 서브테스트 이름
        in   string
        want string
    }{
        {"spaces", "Hello World", "hello-world"},
        {"punctuation", "Go, is fun!", "go-is-fun"},
        {"empty", "", ""},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) { // 서브테스트
            if got := Slugify(tt.in); got != tt.want {
                t.Errorf("Slugify(%q) = %q, want %q", tt.in, got, tt.want)
            }
        })
    }
}
```

**장점:**

- 케이스 추가가 **한 줄**이다. 엣지 케이스를 빠뜨리지 않게 된다.
- `t.Run` 으로 서브테스트를 만들면 출력에 `TestSlugify/spaces` 처럼 **어느 케이스가 실패했는지** 나오고, `-run TestSlugify/spaces` 로 하나만 돌릴 수 있다.
- 서브테스트 안에서 `t.Fatal` 을 써도 **그 케이스만** 중단되고 다른 케이스는 계속 돈다.

### 에러를 반환하는 함수 테스트

```go
tests := []struct {
    name    string
    in      string
    want    map[string]string
    wantErr error // nil 이면 성공 기대
}{ ... }

got, err := ParseKV(tt.in)
if !errors.Is(err, tt.wantErr) {   // errors.Is(nil, nil) == true
    t.Fatalf("err = %v, want %v", err, tt.wantErr)
}
```

---

## 6. 테스트 헬퍼

```go
func assertEqual(t *testing.T, got, want string) {
    t.Helper() // 실패 시 이 함수가 아니라 "호출한 줄"의 위치를 보고
    if got != want {
        t.Errorf("got %q, want %q", got, want)
    }
}
```

그 외 유용한 것들:

- `t.Cleanup(func(){...})`: 테스트가 끝나면 실행 (defer 와 비슷하지만 헬퍼 안에서 등록해도 테스트 끝에 실행됨)
- `t.TempDir()`: 테스트 후 자동 삭제되는 임시 디렉터리
- `t.Parallel()`: 다른 병렬 테스트와 동시에 실행
- `testdata/` 디렉터리: 테스트용 입력 파일을 두는 관례적인 위치 (go 도구가 무시함)
- `net/http/httptest`: HTTP 핸들러 테스트 (11장에서 사용)

---

## 7. 벤치마크 (Benchmark)

```go
func BenchmarkSlugify(b *testing.B) {
    for b.Loop() {             // Go 1.24+. 이전 버전은 for i := 0; i < b.N; i++
        Slugify("Hello, World! This is Go")
    }
}
```

```bash
go test -bench=. -benchmem ./10-packages-testing/examples/textutil
# BenchmarkSlugify-8   3000000   400 ns/op   64 B/op   2 allocs/op
#                      반복횟수   1회 시간    1회 할당 바이트  1회 할당 횟수
```

Go 가 `b.N` 을 자동으로 늘려가며 의미 있는 측정 시간이 될 때까지 반복한다. 이 시리즈는 Go 1.23 기준이므로 `b.N` 방식을 사용한다.

---

## 8. Example 테스트 — 실행되는 문서

```go
func ExampleSlugify() {
    fmt.Println(Slugify("Hello, World!"))
    // Output: hello-world
}
```

- 함수 이름이 `Example` + 대상 이름.
- 마지막의 **`// Output:` 주석과 실제 출력이 다르면 테스트 실패**이다.
- `go doc` 과 pkg.go.dev 문서에 **사용 예제로 표시**된다. 문서가 코드와 어긋날 수 없게 된다.
- `// Output:` 주석이 없으면 컴파일만 되고 실행되지 않는다.

---

## 9. 퍼즈 테스트 (Fuzzing) 맛보기

```go
func FuzzSlugify(f *testing.F) {
    f.Add("Hello World") // 시드 입력
    f.Fuzz(func(t *testing.T, s string) {
        out := Slugify(s)
        if strings.Contains(out, "--") {
            t.Errorf("Slugify(%q) = %q contains --", s, out)
        }
    })
}
```

`go test -fuzz=FuzzSlugify` 로 실행하면 Go 가 **무작위 입력을 계속 생성**하며 성질(property)이 깨지는 입력을 찾아낸다. 평소 `go test` 에서는 시드 입력만 실행한다.
