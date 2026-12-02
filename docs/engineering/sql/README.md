# SQL 최적화

느린 쿼리를 만났을 때 **실행 계획으로 원인을 찾고, 근거를 갖고 고치는** 방법을 정리한다. 문법은 알지만 "왜 느린지"를 설명하기 어려운 사람을 위한 자료다.

## 원칙

1. **추측하지 말고 측정한다.** 고치기 전에 `EXPLAIN ANALYZE`부터 본다.
2. **옵티마이저의 추정이 틀린 곳을 찾는다.** 느린 쿼리의 상당수는 "예상 행 수"와 "실제 행 수"가 크게 어긋난 곳에서 시작한다.
3. **한 번에 하나만 바꾼다.** 인덱스 추가와 쿼리 수정을 동시에 하면 무엇이 효과가 있었는지 알 수 없다.

## 실습 환경

- 기준 DBMS는 **PostgreSQL 16**이다. MySQL과 다른 부분은 각 장에 따로 적는다.
- 모든 예제는 아래 스크립트로 만든 같은 데이터(고객 10만 명, 주문 100만 건)를 쓴다. 시드를 고정해서 누구나 같은 데이터를 만들 수 있다.

```sql
SELECT setseed(0.42);

CREATE TABLE customers (
  customer_id  int PRIMARY KEY,
  region       text NOT NULL,
  signup_date  date NOT NULL
);
INSERT INTO customers
SELECT i,
       (ARRAY['서울','경기','부산','대구','광주'])[1 + (random()*4)::int],
       date '2020-01-01' + (random()*1800)::int
FROM generate_series(1, 100000) AS i;

CREATE TABLE orders (
  order_id     bigint PRIMARY KEY,
  customer_id  int NOT NULL REFERENCES customers,
  status       text NOT NULL,
  amount       numeric(10,2) NOT NULL,
  ordered_at   timestamptz NOT NULL
);
INSERT INTO orders
SELECT i,
       1 + (random()*99999)::int,
       CASE WHEN random() < 0.95 THEN 'paid'
            WHEN random() < 0.8  THEN 'refunded'
            ELSE 'pending' END,
       round((random()*200000)::numeric, 2),
       timestamptz '2024-01-01' + random() * interval '700 days'
FROM generate_series(1, 1000000) AS i;

ANALYZE;
```

## 목차

| 장                               | 주제                     | 핵심 내용                                                                                                        |
| -------------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| [01](01_explain.md)               | 실행 계획 읽기           | `EXPLAIN`과 `EXPLAIN ANALYZE`, cost·rows·actual time, `BUFFERS`, 계획 트리 읽는 순서, 추정과 실제의 차이 |
| [02](02_index_basics.md)          | 인덱스의 원리            | B-tree 구조, 선택도, Seq Scan·Index Scan·Bitmap Scan·Index Only Scan을 고르는 기준, 물리적 정렬도             |
| [03](03_index_design.md)          | 인덱스 설계              | 복합 인덱스의 컬럼 순서, 커버링 인덱스(`INCLUDE`), 부분 인덱스, 인덱스의 쓰기 비용                             |
| [04](04_sargable.md)              | 인덱스를 못 타는 쿼리    | 컬럼 가공, 암묵적 형변환, `OR` 조건, `LIKE`와 정렬 규칙, 함수 인덱스, `pg_trgm`                            |
| [05](05_joins.md)                 | 조인                     | Nested Loop·Hash Join·Merge Join, 조인 순서, 카디널리티 추정이 계획을 바꾸는 경우                              |
| [06](06_subqueries.md)            | 서브쿼리·CTE·윈도 함수 | `IN`·`EXISTS`·`JOIN`의 차이, `NOT IN`과 NULL, 그룹별 최신 행 뽑기, CTE 인라인                          |
| [07](07_sort_aggregate_paging.md) | 집계·정렬·페이지네이션 | 인덱스로 정렬 생략, `OFFSET` 대신 키셋 페이지네이션, `work_mem`과 디스크 정렬, `GROUP BY` 전략             |
| [08](08_statistics.md)            | 통계와 옵티마이저        | `pg_stats`, 오래된 통계, 상관된 컬럼과 확장 통계                                                               |
| [09](09_writes_operations.md)     | 쓰기와 운영              | 대량 적재(`COPY`), MVCC와 죽은 행, `VACUUM`과 `VACUUM FULL`, 배치 `UPDATE`                               |
| [10](10_analytics.md)             | 분석 쿼리 최적화         | 파티셔닝과 프루닝, BRIN 인덱스, 구체화된 뷰, 병렬 쿼리                                                           |

01장은 이후 모든 장의 기초다. 02–04장은 인덱스, 05–07장은 쿼리 모양, 08장은 옵티마이저, 09–10장은 쓰기와 분석 쿼리를 다룬다.

## 장마다의 구성

각 장은 다른 이론 자료와 같은 네 부분으로 되어 있다.

1. **Part 1. 방법론 배경**: 이 문제가 왜 생기는지
2. **Part 2. 핵심 개념**: 동작 원리와 판단 기준
3. **Part 3. 예제**: 느린 쿼리, 실행 계획, 고친 뒤의 계획과 시간
4. **Part 4. 이론과 실무**: 자주 하는 실수, 실무 메모, 확인 질문

> 모든 예제는 PostgreSQL 16에서 직접 실행한 결과다. 시간을 안정적으로 비교하기 위해 병렬 쿼리는 끄고(`max_parallel_workers_per_gather = 0`) 실행했다(10장의 병렬 쿼리 예제 제외). 시간은 환경에 따라 다르지만 계획의 모양과 행 수는 같다.
