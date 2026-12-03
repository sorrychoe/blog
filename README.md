# blog

공부한 이론과 자료를 정리하는 블로그입니다. → https://sorrychoe.github.io/blog/

[Zensical](https://zensical.org)(블로그 플러그인)로 빌드하고, `main` 에 push 하면 GitHub Actions 가 GitHub Pages 에 배포합니다. 주피터 노트북은 빌드 직전에 Markdown 으로 변환됩니다(`make notebooks`).

## 로컬 미리보기

```bash
make serve    # http://127.0.0.1:8000/blog/  — 저장하면 자동 새로고침
make build    # 배포와 같은 빌드 → site/
```

처음 실행할 때 `.venv` 를 만들고 `requirements.txt` 를 설치합니다. Python 3 만 있으면 됩니다.

## 구조

```
docs/
├── index.md            글 목록 (홈)
├── posts/              블로그 글
├── about.md            소개
├── theory/             이론 — A/B 테스트, 토픽 모델링, 통계 계산
├── engineering/        엔지니어링 — 리눅스, Go, JS/TS, Airflow
├── domain/             도메인 — 부동산 경매
└── .nav.yml            상단 탭 순서 (각 폴더의 .nav.yml 은 사이드바 섹션 순서·제목)
```

## 글 쓰기

`docs/posts/YYYY-MM-DD-slug.md`:

```markdown
---
date: 2026-12-01
slug: knewsr-0-2
categories:
  - 개발 기록        # 이론 · 엔지니어링 · 도메인 · 개발 기록 ...
---

# 제목

목록 카드에 보일 요약 한두 문장.

<!-- more -->

본문...
```

- `<!-- more -->` 는 필수입니다. 그 위가 목록 카드의 요약이 됩니다.
- 카테고리는 처음 쓰는 순간 카테고리 페이지가 자동으로 생깁니다.
- 긴 시리즈 자료는 `theory/`, `engineering/`, `domain/` 아래 폴더로 두고, 해당 폴더의 `.nav.yml` 에 추가하면 사이드바 섹션이 됩니다.

## 배포 (최초 1회)

1. GitHub 에 `blog` 레포를 만들고 push
2. Settings → Pages → Source 를 **GitHub Actions** 로 선택

## 라이선스

글은 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ko), 코드는 MIT 라이선스를 따른다. 자세한 내용은 [LICENSE](LICENSE)를 보면 된다.
