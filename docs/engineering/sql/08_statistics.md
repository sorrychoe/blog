# 08. 통계와 옵티마이저

## Part 1. 방법론 배경

### 개요

- 옵티마이저는 실제 데이터를 읽어 보지 않고 계획을 세운다. 대신 미리 모아 둔 **통계 정보**로 "이 조건이면 몇 행이 나올까"를 추정한다.
- 통계가 오래되었거나, 통계로 표현할 수 없는 조건이면 추정이 틀린다. 추정이 틀리면 조인 방법, 인덱스 사용 여부, 메모리 계획이 모두 틀어진다(05장).

### 활용 분야

- 대량 적재 직후 쿼리가 갑자기 느려질 때, 조건 두 개를 함께 걸면 추정이 엉망일 때, 실행 계획이 데이터 변화에 따라 바뀔 때.

## Part 2. 핵심 개념

### pg_stats에 저장되는 것

`ANALYZE`는 테이블에서 표본(기본 3만 행)을 뽑아 컬럼별 통계를 만든다.

| 항목 | 의미 | 쓰임 |
|---|---|---|
| `n_distinct` | 서로 다른 값의 수(음수면 전체 행 대비 비율) | 같음 조건, GROUP BY 결과 행 수 추정 |
| `most_common_vals` / `most_common_freqs` | 자주 나오는 값과 그 비율 | 치우친 값의 행 수 추정 |
| `histogram_bounds` | 나머지 값의 분포를 같은 크기 구간으로 나눈 경계 | 범위 조건 추정 |
| `correlation` | 값 순서와 저장 순서의 일치 정도 | 인덱스 스캔 비용 추정(02장) |

### 독립성 가정

조건이 두 개면 옵티마이저는 기본적으로 두 조건이 **독립**이라고 보고 선택도를 곱한다.

$$
P(A \text{ and } B) = P(A) \times P(B)
$$

도시와 시·도처럼 강하게 연관된 컬럼이면 이 곱이 실제보다 훨씬 작게 나온다. **확장 통계**(`CREATE STATISTICS`)로 두 컬럼의 관계를 따로 알려 줄 수 있다.

### 통계는 언제 갱신되나

- autovacuum이 변경된 행 수가 일정 비율(기본 10%)을 넘으면 자동으로 `ANALYZE`한다.
- 대량 적재 직후에는 autovacuum이 돌기 전에 쿼리가 먼저 실행될 수 있다. 이때 옛 통계로 계획을 세운다.

## Part 3. 예제

### 1) 통계 들여다보기

```sql
SELECT attname, n_distinct, most_common_vals, most_common_freqs
FROM pg_stats WHERE tablename = 'orders' AND attname IN ('status', 'customer_id');
```

```
   attname   | n_distinct |    most_common_vals     |        most_common_freqs        
-------------+------------+-------------------------+---------------------------------
 customer_id |      94195 |                         | 
 status      |          3 | {paid,refunded,pending} | {0.94883335,0.0415,0.009666666}
```

- `status`는 세 값의 비율을 정확히 알고 있다. 02장에서 `pending`에는 인덱스, `paid`에는 Seq Scan을 고른 근거가 이것이다.
- `customer_id`의 실제 고유값은 99,994개인데 표본으로 추정한 값은 94,195개다. 통계는 **표본 추정치**라 조금씩 틀린다.

### 2) 오래된 통계

1,000행일 때 통계를 만든 테이블에 100만 행을 더 넣고, 통계를 갱신하지 않은 채 조회한다.

```sql
CREATE TABLE events (id int, kind text) WITH (autovacuum_enabled = false);
INSERT INTO events SELECT i, 'view' FROM generate_series(1, 1000) i;
ANALYZE events;    -- 이 시점의 통계: kind는 모두 'view'

INSERT INTO events
SELECT i, CASE WHEN i % 2 = 0 THEN 'click' ELSE 'view' END
FROM generate_series(1001, 1000000) i;

EXPLAIN ANALYZE SELECT count(*) FROM events WHERE kind = 'click';
```

```
 Aggregate  (cost=16668.50..16668.51 rows=1 width=8) (actual time=124.831..124.832 rows=1 loops=1)
   ->  Seq Scan on events  (cost=0.00..16668.50 rows=1 width=0) (actual time=0.077..101.419 rows=499500 loops=1)
         Filter: (kind = 'click'::text)
```

- 예상 **1행**, 실제 **499,500행**. 옛 통계에는 `click`이 아예 없었다.
- 이 쿼리는 단순해서 계획이 크게 틀어지지 않았지만, 이 결과를 다른 테이블과 조인한다면 옵티마이저는 "1행"을 믿고 Nested Loop를 고를 것이다.

```sql
ANALYZE events;
-- 같은 쿼리
```

```
   ->  Seq Scan on events  (cost=0.00..17906.00 rows=494333 width=0) (actual time=0.070..81.347 rows=499500 loops=1)
```

- 통계를 갱신하자 추정이 494,333행으로 실제와 거의 같아졌다.
- 통계가 얼마나 오래되었는지는 `pg_stat_user_tables`의 `n_mod_since_analyze`(마지막 ANALYZE 이후 바뀐 행 수)와 `last_analyze`, `last_autoanalyze`로 확인한다.

### 3) 상관된 컬럼과 확장 통계

도시(100개)와 시·도(10개)가 있고, 각 도시는 정확히 한 시·도에 속한다.

```sql
CREATE TABLE addr AS
SELECT i AS id, (i % 100) AS city_id, (i % 100) / 10 AS region_id
FROM generate_series(1, 1000000) i;
ANALYZE addr;

EXPLAIN ANALYZE SELECT count(*) FROM addr WHERE city_id = 42 AND region_id = 4;
```

```
   ->  Seq Scan on addr  (cost=0.00..20440.00 rows=1044 width=0) (actual time=0.037..61.817 rows=10000 loops=1)
         Filter: ((city_id = 42) AND (region_id = 4))
```

- 42번 도시는 4번 시·도에 속하므로, 두 번째 조건은 아무것도 더 거르지 않는다. 실제 10,000행이다.
- 옵티마이저는 두 조건을 독립으로 보고 1% × 10% = 0.1%, **약 1,000행**으로 추정했다. 10배 적다.

```sql
CREATE STATISTICS addr_city_region (dependencies) ON city_id, region_id FROM addr;
ANALYZE addr;
-- 같은 쿼리
```

```
   ->  Seq Scan on addr  (cost=0.00..20440.00 rows=9200 width=0) (actual time=0.020..59.797 rows=10000 loops=1)
```

```sql
SELECT dependencies FROM pg_stats_ext WHERE statistics_name = 'addr_city_region';
--      dependencies     
-- {"2 => 3": 1.000000}
```

- 확장 통계가 "2번 컬럼(city_id)이 정해지면 3번 컬럼(region_id)이 100% 정해진다"는 관계를 학습했다. 추정이 9,200행으로 실제에 가까워졌다.
- 확장 통계에는 `dependencies` 외에 조합별 고유값 수(`ndistinct`, GROUP BY 추정용)와 조합별 빈도(`mcv`)도 있다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **대량 적재 후 `ANALYZE`를 하지 않는다.** 배치 작업 마지막에 `ANALYZE 테이블명`을 넣자. 수백만 행이어도 표본만 읽으므로 몇 초면 끝난다.
- **임시 테이블의 통계를 잊는다.** autovacuum은 임시 테이블을 분석하지 않는다. 임시 테이블에 데이터를 넣고 조인한다면 직접 `ANALYZE`하자.
- **상관된 조건이 많은 쿼리를 방치한다.** 국가-도시, 카테고리-하위 카테고리, 상품-브랜드처럼 계층 관계가 있는 컬럼은 확장 통계 후보다.
- **통계 문제를 인덱스로 해결하려 한다.** 추정이 틀린 원인이 통계라면 인덱스를 늘려도 옵티마이저는 계속 틀린 선택을 한다.

### 실무 메모

- 실행 계획에서 예상 rows와 실제 rows가 크게 다르면 원인을 이 순서로 확인한다.
  1. 통계가 오래되었는가? (`n_mod_since_analyze`)
  2. 조건에 함수·연산이 있어 통계를 쓸 수 없는가? (04장)
  3. 상관된 컬럼 조건이 여러 개인가? (확장 통계)
  4. 분포가 치우쳤는데 표본이 부족한가? (`ALTER TABLE ... ALTER COLUMN ... SET STATISTICS 1000`으로 특정 컬럼의 표본을 늘린다. 기본값은 `default_statistics_target = 100`)
- 자주 바뀌는 큰 테이블은 테이블 단위로 autovacuum 기준을 낮출 수 있다(`autovacuum_analyze_scale_factor`).

### 확인 질문

1. 통계를 갱신하지 않은 테이블에서 예상 1행, 실제 50만 행이 나온 이유는 무엇인가?
2. 두 조건을 함께 걸 때 옵티마이저는 기본적으로 어떤 가정을 하는가?
3. 확장 통계 `dependencies`는 어떤 경우에 추정을 바로잡아 주는가?
4. 배치 적재 작업 마지막에 `ANALYZE`를 넣어야 하는 이유는 무엇인가?
