# 10. 분석 쿼리 최적화

## Part 1. 방법론 배경

### 개요

- 서비스 쿼리는 몇 행을 빠르게 찾는 것이 목표지만, 분석 쿼리는 **많은 행을 읽어 집계**하는 것이 목표다. "지난달 지역별 매출", "일별 주문 추이" 같은 쿼리는 인덱스로 몇 행만 찾는 방식이 통하지 않는다.
- 분석 쿼리는 **덜 읽는 것**과 **미리 계산해 두는 것**으로 빨라진다. PostgreSQL에서는 파티셔닝, BRIN 인덱스, 구체화된 뷰, 병렬 쿼리가 이 역할을 한다.

### 활용 분야

- 시계열 데이터(로그, 이벤트, 주문) 저장과 조회, 대시보드, 정기 리포트, 오래된 데이터 보관·삭제.

## Part 2. 핵심 개념

### 파티셔닝과 파티션 프루닝

- 큰 테이블을 기준 컬럼(보통 날짜)의 범위로 여러 개의 작은 테이블(파티션)로 나눈다.
- 조건에 맞지 않는 파티션은 아예 읽지 않는다(**파티션 프루닝**). 단, 조건이 파티션 키를 **그대로** 비교해야 한다(04장과 같은 원리).
- 오래된 데이터는 파티션째로 `DROP`하거나 `DETACH`하면 되므로 대량 `DELETE`가 필요 없다.

### BRIN 인덱스

- B-tree는 행마다 항목을 저장한다. **BRIN**은 페이지 묶음(기본 128페이지)마다 최솟값과 최댓값만 저장한다.
- 그래서 매우 작다. 대신 값이 저장 순서와 맞게 정렬되어 있을 때(correlation이 1에 가까울 때)만 효과가 있다. 시간순으로 쌓이는 로그 테이블이 대표적이다.

### 구체화된 뷰

- 쿼리 결과를 테이블처럼 저장해 둔다. 조회는 빠르지만 원본이 바뀌어도 자동으로 갱신되지 않는다. `REFRESH MATERIALIZED VIEW`로 다시 계산한다.
- `CONCURRENTLY` 옵션을 쓰면 갱신하는 동안에도 조회를 막지 않는다. 고유 인덱스가 있어야 한다.

### 병렬 쿼리

큰 테이블을 여러 작업자 프로세스가 나눠 읽고 부분 집계한 뒤 합친다. `max_parallel_workers_per_gather`로 쿼리당 작업자 수를 정한다.

## Part 3. 예제

### 1) 월별 파티셔닝

```sql
CREATE TABLE orders_p (LIKE orders) PARTITION BY RANGE (ordered_at);

-- 2024-01 ~ 2025-12, 월별 파티션 24개
DO $$ DECLARE d date := '2024-01-01'; BEGIN
  WHILE d < '2026-01-01' LOOP
    EXECUTE format('CREATE TABLE orders_p_%s PARTITION OF orders_p FOR VALUES FROM (%L) TO (%L)',
                   to_char(d, 'YYYYMM'), d, d + interval '1 month');
    d := d + interval '1 month';
  END LOOP;
END $$;

INSERT INTO orders_p SELECT * FROM orders;
ANALYZE orders_p;
```

2025년 3월 매출을 구한다.

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT count(*), sum(amount) FROM orders_p
WHERE ordered_at >= '2025-03-01' AND ordered_at < '2025-04-01';
```

```
 Aggregate (actual time=9.700..9.701 rows=1 loops=1)
   ->  Seq Scan on orders_p_202503 orders_p (actual time=0.006..5.812 rows=44016 loops=1)
 Execution Time: 9.716 ms
```

- 24개 파티션 중 **3월 파티션 하나만** 읽었다. 인덱스 없이 Seq Scan인데도 9.7ms다.
- 같은 쿼리를 파티션이 없는 `orders`에서 `ordered_at` 인덱스로 실행하면 45.7ms가 걸렸다. 인덱스는 4.4만 행의 위치를 찾은 뒤 테이블 페이지 8,266개를 흩어서 읽어야 했기 때문이다.

조건을 함수로 쓰면 프루닝이 되지 않는다.

```sql
EXPLAIN (COSTS OFF)
SELECT count(*) FROM orders_p WHERE date_trunc('month', ordered_at) = '2025-03-01';
```

```
 Aggregate
   ->  Append
         ->  Seq Scan on orders_p_202401 orders_p_1
               Filter: (date_trunc('month'::text, ordered_at) = '2025-03-01 00:00:00+09'::timestamp with time zone)
         ->  Seq Scan on orders_p_202402 orders_p_2
         ... (24개 파티션 모두)
```

### 2) BRIN 인덱스

시간순으로 쌓인 로그 테이블을 흉내 내려고 주문을 날짜순으로 정렬해 새 테이블에 넣는다.

```sql
CREATE TABLE events_log AS SELECT * FROM orders ORDER BY ordered_at;
CREATE INDEX events_log_btree ON events_log (ordered_at);
CREATE INDEX events_log_brin  ON events_log USING brin (ordered_at);
VACUUM ANALYZE events_log;
```

| 인덱스 | 크기 |
|---|---|
| B-tree | 21 MB |
| BRIN | **24 kB** |

- BRIN은 B-tree의 약 900분의 1 크기다.

B-tree를 지우고 BRIN만으로 일주일치를 조회한다.

```sql
DROP INDEX events_log_btree;

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT count(*), sum(amount) FROM events_log
WHERE ordered_at >= '2025-03-01' AND ordered_at < '2025-03-08';
```

```
 Aggregate (actual time=4.033..4.034 rows=1 loops=1)
   Buffers: shared hit=5 read=256 written=10
   ->  Bitmap Heap Scan on events_log (actual time=0.699..3.250 rows=10051 loops=1)
         Rows Removed by Index Recheck: 20759
         Heap Blocks: lossy=256
         ->  Bitmap Index Scan on events_log_brin (actual time=0.021..0.021 rows=2560 loops=1)
 Execution Time: 4.053 ms
```

- BRIN이 후보 페이지 묶음 두 개(256페이지)를 골랐고, 그 안에서 조건에 맞지 않는 2만 행을 다시 걸렀다(`Rows Removed by Index Recheck`). 테이블 8,300여 페이지 중 256페이지만 읽었다.

같은 BRIN을 **정렬되지 않은** 원래 `orders` 테이블에 만들면:

```
 Aggregate (actual time=60.269..60.270 rows=1 loops=1)
   ->  Seq Scan on orders (actual time=0.015..59.351 rows=10051 loops=1)
 Execution Time: 60.296 ms
```

- 모든 페이지 묶음에 모든 날짜가 섞여 있어서 BRIN으로 걸러낼 수 있는 것이 없다. 옵티마이저는 BRIN을 쓰지 않았다.

### 3) 구체화된 뷰

일별 결제 매출을 미리 집계해 둔다.

```sql
CREATE MATERIALIZED VIEW daily_revenue AS
SELECT date_trunc('day', ordered_at) AS day, count(*) AS orders, sum(amount) AS revenue
FROM orders WHERE status = 'paid'
GROUP BY 1;

CREATE UNIQUE INDEX ON daily_revenue (day);   -- CONCURRENTLY 갱신에 필요
```

2025년 상반기 매출을 두 방식으로 구한다. 결과는 같다(24,429,405,214.66).

```sql
SELECT sum(amount) FROM orders
WHERE status = 'paid' AND ordered_at >= '2025-01-01' AND ordered_at < '2025-07-01';
-- 77 ms

SELECT sum(revenue) FROM daily_revenue
WHERE day >= '2025-01-01' AND day < '2025-07-01';
-- 1 ms
```

```sql
REFRESH MATERIALIZED VIEW CONCURRENTLY daily_revenue;   -- 293 ms
```

- 100만 행 대신 미리 계산된 700행(일수)에서 181행만 더하면 된다.
- 대가는 **신선도**다. 마지막 갱신 이후의 주문은 반영되지 않는다. 대시보드라면 매시간·매일 갱신하는 식으로 정한다.

### 4) 병렬 쿼리

```sql
SET max_parallel_workers_per_gather = 0;
SELECT status, count(*), avg(amount) FROM orders GROUP BY status;   -- 144 ms

SET max_parallel_workers_per_gather = 4;
SELECT status, count(*), avg(amount) FROM orders GROUP BY status;   -- 69 ms
```

```
 Finalize GroupAggregate (actual time=79.175..83.412 rows=3 loops=1)
   ->  Gather Merge (actual time=79.161..83.395 rows=9 loops=1)
         Workers Planned: 2
         Workers Launched: 2
         ->  Sort (actual time=76.722..76.723 rows=3 loops=3)
               ->  Partial HashAggregate (actual time=76.699..76.701 rows=3 loops=3)
                     ->  Parallel Seq Scan on orders (actual time=0.007..19.035 rows=333333 loops=3)
```

- 작업자 2개와 주 프로세스가 각각 약 33만 행을 읽고(`loops=3`) 부분 집계한 뒤 합쳤다. 시간이 절반으로 줄었다.
- 4개까지 허용했지만 옵티마이저는 테이블 크기를 보고 2개를 골랐다. 테이블이 클수록 더 많은 작업자를 쓴다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **파티션을 너무 잘게 나눈다.** 파티션이 수천 개면 계획 시간이 늘고 관리가 어려워진다. 쿼리가 주로 보는 기간 단위(월, 주)로 나누자.
- **파티션 키를 함수로 감싼다.** 프루닝이 되지 않아 모든 파티션을 읽는다.
- **정렬되지 않은 컬럼에 BRIN을 만든다.** 아무것도 걸러내지 못한다. `pg_stats.correlation`이 1에 가까운지 먼저 확인하자.
- **구체화된 뷰를 실시간 데이터처럼 쓴다.** 갱신 주기를 정하고, 화면에 "기준 시각"을 표시하자.
- **분석 쿼리를 서비스 DB에서 돌린다.** 큰 집계는 서비스 쿼리와 자원을 다툰다. 읽기 전용 복제본이나 별도 분석 DB로 분리하는 것을 검토하자.

### 실무 메모

- 시계열 데이터의 기본 조합: **날짜 기준 파티셔닝 + 파티션 안의 BRIN(또는 필요한 B-tree) + 일·시간 단위 집계 테이블(구체화된 뷰)**.
- 오래된 데이터 삭제는 `DELETE` 대신 파티션 `DROP`으로 한다. 순식간에 끝나고 죽은 행도 남지 않는다(09장).
- 집계 결과를 주기적으로 쌓는 테이블(롤업 테이블)은 구체화된 뷰보다 유연하다. 마지막 집계 이후 구간만 계산해서 더할 수 있다.

### 확인 질문

1. 파티셔닝된 테이블에서 3월 데이터만 조회할 때 인덱스 없이도 빠른 이유는 무엇인가?
2. `date_trunc('month', ordered_at) = ...` 조건이 파티션 프루닝을 막는 이유는 무엇인가?
3. BRIN 인덱스가 효과적인 테이블과 그렇지 않은 테이블의 차이는 무엇인가?
4. 구체화된 뷰를 쓸 때 포기하는 것은 무엇인가?
