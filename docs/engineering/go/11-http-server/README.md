# 11. HTTP 서버 — net/http, JSON, 라우팅, 미들웨어

> 예제 실행: `go run ./11-http-server/examples` (서버를 띄우고 스스로 요청을 보낸 뒤 종료한다)

지금까지 배운 모든 것(구조체, 인터페이스, 에러, 고루틴, Mutex, context, 테스트)이 모이는 마지막 장이다. Go 는 **표준 라이브러리 `net/http` 만으로 실서비스 수준의 HTTP 서버**를 만들 수 있다. Spring, Express 같은 프레임워크 없이도 된다.

---

## 1. 가장 작은 서버

```go
package main

import (
    "fmt"
    "net/http"
)

func main() {
    http.HandleFunc("/hello", func(w http.ResponseWriter, r *http.Request) {
        fmt.Fprintln(w, "Hello, HTTP!")
    })
    http.ListenAndServe(":8080", nil) // 블록됨. 에러가 나야만 반환
}
```

- `w http.ResponseWriter`: **응답을 쓰는 곳**. `io.Writer` 를 만족하므로 `fmt.Fprintln(w, ...)` 이 된다 (05장).
- `r *http.Request`: **요청 정보**. 메서드(`r.Method`), URL(`r.URL.Path`, `r.URL.Query()`), 헤더(`r.Header`), 바디(`r.Body`), 컨텍스트(`r.Context()`).
- **요청마다 새 고루틴**에서 핸들러가 실행된다. 즉 핸들러는 **동시에 여러 개 실행될 수 있으므로**, 공유 데이터는 반드시 Mutex 로 보호해야 한다 (08장).

---

## 2. Handler 인터페이스 — net/http 의 핵심

```go
type Handler interface {
    ServeHTTP(ResponseWriter, *Request)
}
```

**`ServeHTTP` 메서드 하나만 있으면 무엇이든 HTTP 핸들러**이다. 라우터(`ServeMux`)도, 미들웨어도, 여러분의 서버 구조체도 모두 Handler 이다.

### HandlerFunc — 함수를 Handler 로 바꾸는 어댑터

```go
type HandlerFunc func(ResponseWriter, *Request)

func (f HandlerFunc) ServeHTTP(w ResponseWriter, r *Request) {
    f(w, r) // 자기 자신(함수)을 호출
}
```

**함수 타입에 메서드를 붙여서** 인터페이스를 만족시키는 기법이다 (04장: 구조체가 아닌 타입에도 메서드를 붙일 수 있다). 덕분에 평범한 함수를 `http.HandlerFunc(myFunc)` 로 변환하면 Handler 가 된다.

---

## 3. 라우팅 — ServeMux (Go 1.22+ 패턴)

```go
mux := http.NewServeMux()
mux.HandleFunc("GET /todos", listTodos)            // 메서드 + 경로
mux.HandleFunc("POST /todos", createTodo)
mux.HandleFunc("GET /todos/{id}", getTodo)         // {id}: 경로 파라미터
mux.HandleFunc("DELETE /todos/{id}", deleteTodo)
mux.HandleFunc("GET /static/", serveStatic)        // 끝이 / 이면 하위 경로 전부 매칭
mux.HandleFunc("GET /{$}", home)                   // {$}: 정확히 "/" 만

http.ListenAndServe(":8080", mux)
```

핸들러 안에서 경로 파라미터 꺼내기:

```go
func getTodo(w http.ResponseWriter, r *http.Request) {
    idStr := r.PathValue("id")       // 항상 문자열
    id, err := strconv.Atoi(idStr)   // 숫자로 변환은 직접 + 실패 처리
    if err != nil {
        http.Error(w, "invalid id", http.StatusBadRequest)
        return
    }
    ...
}
```

- 메서드가 맞지 않으면(`PUT /todos`) mux 가 자동으로 **405 Method Not Allowed** 를, 경로가 없으면 **404** 를 응답한다.
- Go 1.22 이전에는 메서드·경로 파라미터를 지원하지 않아서 `gorilla/mux`, `chi` 같은 외부 라우터를 많이 썼다. 지금은 표준만으로 충분한 경우가 많다.

---

## 4. 응답 쓰기 — 순서가 중요하다

```go
w.Header().Set("Content-Type", "application/json") // ① 헤더 설정
w.WriteHeader(http.StatusCreated)                  // ② 상태 코드 (한 번만!)
w.Write([]byte(`{"id":1}`))                        // ③ 바디
```

- **`WriteHeader` 이후에 헤더를 바꿔도 반영되지 않는다.** 헤더는 상태 코드와 함께 이미 전송되었기 때문이다.
- `WriteHeader` 를 호출하지 않고 `Write` 하면 자동으로 **200 OK** 가 된다.
- `WriteHeader` 를 두 번 호출하면 두 번째는 무시되고 로그에 경고가 찍힌다 (`superfluous response.WriteHeader call`).
- 상태 코드는 숫자 대신 **`http.StatusOK`, `http.StatusNotFound` 같은 상수**를 쓰자.
- ⚠️ 에러 응답을 쓴 뒤 **`return` 을 빠뜨리는 것**이 가장 흔한 버그이다. 아래 코드가 계속 실행되어 응답이 두 번 써진다.

### 자주 쓰는 상태 코드

| 코드 | 상수 | 언제 |
|---|---|---|
| 200 | `StatusOK` | 조회/수정 성공 |
| 201 | `StatusCreated` | 생성 성공 |
| 204 | `StatusNoContent` | 성공했지만 바디 없음 (삭제) |
| 400 | `StatusBadRequest` | 잘못된 입력 (JSON 깨짐, 필수 값 누락) |
| 404 | `StatusNotFound` | 리소스 없음 |
| 405 | `StatusMethodNotAllowed` | 메서드 불일치 |
| 500 | `StatusInternalServerError` | 서버 내부 오류 |

---

## 5. JSON 다루기 — encoding/json

### 구조체 태그로 필드 이름 매핑

```go
type Todo struct {
    ID     int       `json:"id"`              // JSON 키 이름 지정
    Title  string    `json:"title"`
    Done   bool      `json:"done"`
    secret string                             // 소문자 필드는 JSON 에 포함되지 않음 (unexported)
    Note   string    `json:"note,omitempty"`  // 제로 값이면 생략
    Tmp    string    `json:"-"`               // 항상 제외
}
```

**JSON 패키지는 리플렉션으로 동작하므로 exported(대문자) 필드만 볼 수 있다.** 소문자 필드는 조용히 무시된다 — 흔한 실수이다.

### 인코딩 (Go → JSON)

```go
json.NewEncoder(w).Encode(todo)    // 스트림(w)에 바로 씀. 핸들러에서 주로 사용
b, err := json.Marshal(todo)       // []byte 로 반환
```

⚠️ **nil 슬라이스는 `null`, 빈 슬라이스는 `[]` 로 인코딩된다** (03장). API 클라이언트가 배열을 기대한다면 `make([]Todo, 0)` 으로 만드자.

### 디코딩 (JSON → Go)

```go
var req struct {
    Title string `json:"title"`
}
if err := json.NewDecoder(r.Body).Decode(&req); err != nil { // 포인터를 넘겨야 채워줌
    // 400 Bad Request
}
```

- JSON 에 없는 필드는 **제로 값**으로 남는다. 그래서 `{"done": false}` 와 `{}`(done 생략)를 구분할 수 없다.
- **"보냈는지 안 보냈는지" 구분이 필요하면 포인터 필드**를 쓴다 (PATCH 요청에서 필수):

```go
type updateRequest struct {
    Title *string `json:"title"` // 안 보내면 nil, 보내면 값의 주소
    Done  *bool   `json:"done"`
}
if req.Done != nil {
    todo.Done = *req.Done
}
```

### 보안: 요청 바디 크기 제한

신뢰할 수 없는 클라이언트가 수 GB 짜리 바디를 보낼 수 있다. `http.MaxBytesReader` 로 상한을 걸어 두자.

```go
r.Body = http.MaxBytesReader(w, r.Body, 1<<20) // 1MB 초과 시 읽기 에러
```

---

## 6. 상태를 가진 서버 — 구조체 + 메서드 핸들러

전역 변수 대신 **서버 구조체에 상태(저장소, 설정, 로거)를 두고, 메서드를 핸들러로 등록**하는 것이 정석이다.

```go
type Server struct {
    mu    sync.Mutex      // 핸들러는 동시에 실행되므로 필수
    todos map[int]Todo
    mux   *http.ServeMux
}

func NewServer() *Server {
    s := &Server{todos: map[int]Todo{}, mux: http.NewServeMux()}
    s.mux.HandleFunc("GET /todos", s.handleList) // 메서드 값(method value): s 가 바인딩된 함수
    return s
}

// Server 자체를 http.Handler 로 만들기
func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
    s.mux.ServeHTTP(w, r)
}
```

`s.handleList` 처럼 **리시버가 묶인 메서드는 그 자체로 함수 값**이 되어(`func(w, r)`), `HandleFunc` 에 바로 넘길 수 있다.

---

## 7. 미들웨어 (Middleware)

**Handler 를 받아서 Handler 를 반환하는 함수**이다. 모든 요청에 공통으로 적용할 로직(로깅, 인증, panic 복구, CORS, 요청 ID 부여)을 핸들러 앞뒤에 끼워 넣는다. 02장의 클로저가 여기서 빛난다.

```go
func Logging(logger *log.Logger, next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        start := time.Now()
        next.ServeHTTP(w, r)                                  // 실제 핸들러 실행
        logger.Printf("%s %s %v", r.Method, r.URL.Path, time.Since(start)) // 후처리
    })
}

handler := Logging(logger, Auth(mux)) // 양파처럼 감싼다: Logging → Auth → mux
```

### 상태 코드를 로깅하려면? — 임베딩으로 ResponseWriter 감싸기

`ResponseWriter` 에는 "어떤 상태 코드를 썼는지" 묻는 메서드가 없다. 그래서 **ResponseWriter 를 임베딩한 구조체**로 감싸서 `WriteHeader` 만 가로챈다 (04장 임베딩 + 05장 인터페이스).

```go
type statusRecorder struct {
    http.ResponseWriter // 임베딩: Header(), Write() 는 원본 그대로 승격
    status int
}

func (r *statusRecorder) WriteHeader(code int) { // WriteHeader 만 "가로챔"
    r.status = code
    r.ResponseWriter.WriteHeader(code)
}
```

`WriteHeader` 를 호출하지 않고 바로 `Write` 하는 핸들러도 있으므로 `status` 의 초기값은 **200** 으로 둬야 한다.

---

## 8. httptest — 서버를 띄우지 않고 핸들러 테스트

```go
func TestHello(t *testing.T) {
    srv := NewServer()
    req := httptest.NewRequest("GET", "/todos", nil)  // 가짜 요청
    rec := httptest.NewRecorder()                     // 응답을 기록하는 ResponseWriter

    srv.ServeHTTP(rec, req)                           // 핸들러 직접 호출

    if rec.Code != http.StatusOK { ... }
    body := rec.Body.String()
}
```

포트를 열지 않으므로 빠르고, 병렬로 돌려도 충돌이 없다. 실제 네트워크 통신까지 테스트하려면 `httptest.NewServer(handler)` 를 쓴다 (임의 포트로 진짜 서버를 띄움).

---

## 9. 운영 환경 팁

- `http.ListenAndServe` 는 **타임아웃이 없다.** 느린 클라이언트가 연결을 계속 붙잡을 수 있으므로 실서비스에서는 `http.Server` 를 직접 만들어 `ReadTimeout`, `WriteTimeout`, `IdleTimeout` 을 설정하자.
- **Graceful shutdown**: 종료 신호(Ctrl+C)를 받으면 새 요청은 거부하고, 처리 중인 요청은 끝날 때까지 기다린 뒤 종료한다. `srv.Shutdown(ctx)` (09장의 context 사용).
- 핸들러 안에서 DB/외부 API 를 호출할 때는 **`r.Context()` 를 넘기자.** 클라이언트가 연결을 끊으면 자동으로 취소된다 (09장).
