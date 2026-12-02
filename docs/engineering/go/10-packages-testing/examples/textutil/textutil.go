// Package textutil 은 10장 예제용 텍스트 유틸리티입니다. examples/main.go 가 import 해서 씁니다.
package textutil

import (
	"strings"
	"unicode"
)

// Slugify 는 문자열을 URL 에 쓰기 좋은 형태로 바꿉니다. "Hello, World!" → "hello-world"
func Slugify(s string) string {
	var b strings.Builder
	pendingDash := false
	for _, r := range strings.ToLower(s) {
		if !isSlugRune(r) {
			pendingDash = b.Len() > 0 // 맨 앞의 구분자는 무시
			continue
		}
		if pendingDash {
			b.WriteByte('-')
			pendingDash = false
		}
		b.WriteRune(r)
	}
	return b.String()
}

// isSlugRune 은 소문자로 시작하므로 이 패키지 안에서만 쓸 수 있습니다.
func isSlugRune(r rune) bool {
	return unicode.IsLetter(r) || unicode.IsDigit(r)
}
