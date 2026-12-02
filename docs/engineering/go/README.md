# Go 실전 학습

**다른 프로그래밍 언어를 이미 다룰 줄 알고, 백엔드 기초 지식이 있는 개발자**를 위한 Go 학습 블로그이다.

"변수란 무엇인가" 같은 기초는 건너뛰고, **"다른 언어와 무엇이 다른가", "Go 에서는 왜 이렇게 하는가", "어디서 실수하기 쉬운가"** 에 집중한다. 

---

## 커리큘럼

| 장                        | 주제            | 핵심 개념                                                                                              |
| ------------------------- | --------------- | ------------------------------------------------------------------------------------------------------ |
| [01](01-basics/)           | 기초 문법       | 변수 선언, 제로 값, 명시적 형변환, **`iota`**, `for` 하나뿐인 반복문, break 없는 `switch`  |
| [02](02-functions/)        | 함수            | 다중 반환, 이름 있는 반환값, 가변 인자, 일급 함수, **클로저**, **`defer`**               |
| [03](03-collections/)      | 컬렉션          | **슬라이스 내부 구조**(ptr/len/cap), `append` 함정, 맵, 문자열/byte/rune, `slices`·`maps` |
| [04](04-structs-methods/)  | 구조체와 메서드 | 포인터, 생성자 관례, **값 vs 포인터 리시버**, 임베딩(상속 대신 조합)                             |
| [05](05-interfaces/)       | 인터페이스      | **암묵적 구현**, 작은 인터페이스, **nil 인터페이스 함정**, 타입 단언, 타입 스위치          |
| [06](06-errors/)           | 에러 처리       | 센티넬 에러, **`%w` 래핑**, `errors.Is`/`As`, `panic`/`recover`                        |
| [07](07-generics/)         | 제네릭          | 타입 파라미터, 제약, `~`, `comparable`, `cmp.Ordered`, 제네릭 타입                               |
| [08](08-concurrency/)      | 동시성          | **고루틴, 채널**, `select`, `WaitGroup`, `Mutex`, 레이스 디텍터, 워커 풀, 팬인             |
| [09](09-context/)          | context         | 취소 전파, 타임아웃, `ctx.Done()`, `WithValue`, 고루틴 누수 방지                                   |
| [10](10-packages-testing/) | 패키지와 테스트 | 모듈, 패키지, 공개 범위, **테이블 주도 테스트**, 서브테스트, 벤치마크, Example                   |
| [11](11-http-server/)      | HTTP 서버       | `net/http`, Go 1.22 라우팅, JSON, 미들웨어, `httptest`, graceful shutdown                          |

장마다 이전 장의 내용을 사용하므로 **순서대로 진행하는 것을 권장**한다. 특히 03(슬라이스), 05(인터페이스), 08(동시성)은 Go 를 Go 답게 만드는 핵심이니 시간을 충분히 들이자.

---

## 시작하기

### 요구 사항

- **Go 1.23 이상**. `go version` 으로 확인하자.
  - `command not found: go` 가 나오는데 `/usr/local/go` 에 설치되어 있다면 PATH 에 추가하자:
    `echo 'export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin' >> ~/.zshrc && source ~/.zshrc`
  - 설치가 안 되어 있다면 https://go.dev/dl/ 에서 받자.
- 에디터: **VS Code + Go 확장**(gopls) 또는 **GoLand** 를 권장한다. 저장할 때 `gofmt` 와 import 정리가 자동으로 실행되고, 컴파일 에러가 바로 빨간 줄로 보인다.
- 08장 이후의 `-race` 는 cgo 를 쓰므로 C 컴파일러(gcc)가 필요하다. 없으면 `-race` 를 빼고 실행하자.

### 주요 명령어

```bash
go run ./01-basics/examples                    # 예제 실행
go run -race ./08-concurrency/examples         # 동시성 예제는 -race 와 함께
go vet ./...                                   # 흔한 실수 정적 분석
```

---

## 학습 방법

1. 각 장의 개념을 익힌다. 다른 언어(Java, Python, JS 등)와 비교하는 설명이 많다.
2. **examples** 를 실행해 출력과 코드를 비교한다.
3. 값을 바꾸거나 코드를 고쳐 보며 동작을 확인한다.

---

## 레포지토리 구조

```
golang-bootcamp/
├── README.md              # 이 문서
├── go.mod                 # module golang-bootcamp, go 1.23
├── 01-basics/
│   ├── README.md          # 개념 설명
│   └── examples/main.go   # 실행해 보는 예제
├── 02-functions/
│   ...
└── 11-http-server/
```

### 사용한 도구에 대해

외부 라이브러리 없이 **Go 표준 라이브러리만** 사용한다. 언어 자체와 표준 라이브러리를 이해하는 데 집중하기 위해서이다.

| 용도               | 사용한 것                       | 실무에서 흔히 쓰는 대안 |
| ------------------ | ------------------------------- | ----------------------- |
| HTTP 서버 / 라우팅 | `net/http` (Go 1.22 ServeMux) | chi, gin, echo          |
| 테스트 단언        | `if` + `t.Errorf`           | testify                 |

---

## Go 를 처음 배울 때 기억할 철학

1. **단순함이 최우선.** 기능이 적은 대신 누가 짜도 비슷한 코드가 나온다. 클래스, 상속, 예외, 오버로딩, 삼항 연산자가 **없는 것은 의도된 설계**이다.
2. **명시적인 것이 암묵적인 것보다 낫다.** 형변환, 에러 처리, 의존성이 모두 코드에 드러난다. (`if err != nil` 이 많은 이유)
3. **제로 값을 유용하게.** 선언만 하면 바로 쓸 수 있도록 타입을 설계한다.
4. **조합(composition) > 상속.** 작은 인터페이스와 임베딩을 조합한다.
5. **"Don't communicate by sharing memory; share memory by communicating."** 동시성은 채널로 통신하는 것부터 생각한다.
6. **포맷 논쟁은 없다.** `gofmt` 가 정한 스타일이 유일한 스타일이다.

---

## 더 공부할 자료

- [A Tour of Go](https://go.dev/tour/) — 공식 인터랙티브 튜토리얼 (한국어 지원)
- [Effective Go](https://go.dev/doc/effective_go) — Go 다운 코드 작성법
- [Go by Example](https://gobyexample.com/) — 주제별 짧은 예제 모음
- [Go 표준 라이브러리 문서](https://pkg.go.dev/std)
- [Go Code Review Comments](https://go.dev/wiki/CodeReviewComments) — 코드 리뷰에서 자주 지적되는 관례
