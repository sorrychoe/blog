---
readtime: 150
date: 2026-12-02
slug: sql-optimization
categories:
  - 엔지니어링
---

# SQL 최적화

:simple-postgresql:{ .card-logo }
실행 계획 읽기에서 시작해 인덱스 설계, 인덱스를 못 타는 쿼리, 조인 알고리즘, 서브쿼리와 윈도 함수, 페이지네이션, 통계와 옵티마이저, 쓰기 성능, 그리고 파티셔닝·BRIN·구체화된 뷰를 활용한 분석 쿼리 최적화까지 정리했다.

<!-- more -->

"이 쿼리가 왜 느린가"를 감으로 추측하지 않고 **실행 계획으로 확인한 뒤 고치는** 순서를 익히는 것이 목표다. 예제는 PostgreSQL 16에서 직접 돌린 결과다.

[전체 자료 보기 →](../engineering/sql/README.md)
