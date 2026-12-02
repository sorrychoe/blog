// 11-http-server 개념 예제. 실행: go run ./11-http-server/examples
//
// httptest.NewServer 로 임의 포트에 진짜 서버를 띄우고, 스스로 요청을 보내 결과를 출력한 뒤 종료한다.
// (curl 없이도 요청/응답 흐름을 볼 수 있도록)
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"time"
)

type Greeting struct {
	Message string `json:"message"`
	To      string `json:"to,omitempty"`
	secret  string // 소문자 → JSON 에 포함되지 않음
}

// 구조체에 ServeHTTP 를 구현하면 그 자체로 http.Handler
type healthHandler struct{ startedAt time.Time }

func (h healthHandler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintf(w, "ok (uptime %v)\n", time.Since(h.startedAt).Round(time.Millisecond))
}

func hello(w http.ResponseWriter, r *http.Request) {
	name := r.PathValue("name") // Go 1.22+ 경로 파라미터
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(Greeting{Message: "hello", To: name, secret: "hidden"})
}

func echo(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<10) // 바디 크기 제한 (1KB)
	var in map[string]any
	if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
		http.Error(w, "invalid JSON: "+err.Error(), http.StatusBadRequest)
		return // ⚠️ return 을 빠뜨리지 말 것
	}
	w.Header().Set("Content-Type", "application/json") // 헤더 → 상태 코드 → 바디 순서
	w.WriteHeader(http.StatusCreated)
	json.NewEncoder(w).Encode(map[string]any{"received": in})
}

// 미들웨어: Handler 를 받아 Handler 를 반환
func logging(logger *log.Logger, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		next.ServeHTTP(w, r)
		logger.Printf("%s %s (%v)", r.Method, r.URL.Path, time.Since(start).Round(time.Microsecond))
	})
}

func main() {
	mux := http.NewServeMux()
	mux.Handle("GET /health", healthHandler{startedAt: time.Now()})
	mux.HandleFunc("GET /hello/{name}", hello)
	mux.HandleFunc("POST /echo", echo)
	mux.HandleFunc("GET /search", func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query() // 쿼리 파라미터
		fmt.Fprintf(w, "q=%q page=%q\n", q.Get("q"), q.Get("page"))
	})

	logger := log.New(os.Stdout, "  [server] ", 0)
	srv := httptest.NewServer(logging(logger, mux))
	defer srv.Close()
	fmt.Println("테스트 서버 주소:", srv.URL)

	do := func(method, path, body string) {
		req, _ := http.NewRequest(method, srv.URL+path, strings.NewReader(body))
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			fmt.Println("요청 실패:", err)
			return
		}
		defer resp.Body.Close()
		b, _ := io.ReadAll(resp.Body)
		fmt.Printf("%s %s → %d %s\n    %s\n", method, path, resp.StatusCode,
			resp.Header.Get("Content-Type"), strings.TrimSpace(string(b)))
	}

	fmt.Println()
	do("GET", "/health", "")
	do("GET", "/hello/gopher", "") // secret 필드는 JSON 에 없음
	do("GET", "/search?q=go+lang&page=2", "")
	do("POST", "/echo", `{"title":"Go","n":1}`)
	do("POST", "/echo", `{broken`)    // 400
	do("DELETE", "/hello/gopher", "") // 405 (mux 가 자동 처리)
	do("GET", "/nope", "")            // 404
}
