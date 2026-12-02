# 03. 인덱스 설계

## Part 1. 방법론 배경

### 개요

- 실제 쿼리는 컬럼 하나로만 걸러지지 않는다. "보류 중인 주문을 최신순으로 20건", "환불된 주문의 6월 이후 금액 합계"처럼 **여러 조건과 정렬**이 함께 붙는다.
- 이런 쿼리는 컬럼 하나짜리 인덱스 여러 개보다 **잘 설계한 인덱스 하나**가 훨씬 효과적이다. 이 장에서는 복합 인덱스의 컬럼 순서, 커버링 인덱스, 부분 인덱스를 다루고 인덱스의 비용도 함께 잰다.

### 활용 분야

- 목록 조회 화면(필터 + 정렬 + 페이지), 대시보드 집계 쿼리, 자주 쓰는 조회 패턴 최적화.

## Part 2. 핵심 개념

### 복합 인덱스의 컬럼 순서

복합 인덱스 `(a, b)`는 a로 먼저 정렬하고, a가 같으면 b로 정렬한다. 전화번호부가 성으로 정렬되고 같은 성 안에서 이름으로 정렬된 것과 같다.

- **같음(`=`) 조건 컬럼을 앞에, 범위·정렬 컬럼을 뒤에** 둔다.
- `(status, ordered_at)`은 "status가 pending인 구간" 안에서 ordered_at이 정렬되어 있으므로, 그 구간만 읽으면 된다.
- `(ordered_at, status)`는 날짜 범위 전체를 읽으면서 status를 하나씩 걸러야 한다.
- 앞쪽 컬럼 없이 뒤쪽 컬럼만으로는 인덱스를 효율적으로 쓰기 어렵다.

### 커버링 인덱스

쿼리에 필요한 모든 컬럼이 인덱스에 있으면 테이블을 읽지 않는다(Index Only Scan). 검색에는 쓰지 않고 결과에만 필요한 컬럼은 `INCLUDE`로 잎 노드에만 붙인다.

### 부분 인덱스

`WHERE` 조건을 만족하는 행만 인덱스에 넣는다. 전체의 1%인 `pending` 주문만 자주 조회한다면 인덱스 크기가 100분의 1로 줄어든다.

### 인덱스의 비용

- 행을 넣거나 바꿀 때마다 모든 인덱스도 함께 고쳐야 한다. 인덱스가 많을수록 쓰기가 느려진다.
- 디스크와 메모리(버퍼 캐시)를 차지한다.

## Part 3. 예제

### 코드에 앞서

- 01·02장에서 만든 인덱스 중 `orders_customer_id_idx`만 남겨 둔 상태에서 시작한다.

### 1) 컬럼 하나짜리 인덱스의 한계

보류 중인 주문을 최신순으로 20건 보여 주는 화면이다.

```sql
CREATE INDEX o_status ON orders (status);

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
WHERE status = 'pending' ORDER BY ordered_at DESC LIMIT 20;
```

```
 Limit (actual time=7.251..7.255 rows=20 loops=1)
   Buffers: shared hit=5796 read=12
   ->  Sort (actual time=7.250..7.251 rows=20 loops=1)
         Sort Key: ordered_at DESC
         Sort Method: top-N heapsort  Memory: 27kB
         ->  Index Scan using o_status on orders (actual time=0.033..6.048 rows=10074 loops=1)
               Index Cond: (status = 'pending'::text)
 Execution Time: 7.272 ms
```

- 20건만 필요한데 `pending` 10,074건을 모두 읽고 정렬했다. 읽은 페이지는 5,808개다.

### 2) 복합 인덱스: 같음 조건 + 정렬

```sql
DROP INDEX o_status;
CREATE INDEX o_status_at ON orders (status, ordered_at);

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
WHERE status = 'pending' ORDER BY ordered_at DESC LIMIT 20;
```

```
 Limit (actual time=0.024..0.068 rows=20 loops=1)
   Buffers: shared hit=21 read=4
   ->  Index Scan Backward using o_status_at on orders (actual time=0.022..0.065 rows=20 loops=1)
         Index Cond: (status = 'pending'::text)
 Execution Time: 0.082 ms
```

- `Sort` 노드가 사라졌다. 인덱스가 이미 `pending` 안에서 날짜순이므로 뒤에서부터 20건만 읽고 멈춘다(`Backward`).
- 읽은 페이지 5,808개 → 25개, 시간 7.3ms → 0.08ms.

### 3) 컬럼 순서가 바뀌면

10월 이후 보류 주문 수를 센다.

```sql
-- (status, ordered_at)
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT count(*) FROM orders WHERE status = 'pending' AND ordered_at >= '2025-10-01';
```

```
 Aggregate (actual time=0.176..0.176 rows=1 loops=1)
   Buffers: shared hit=5 read=3
   ->  Index Only Scan using o_status_at on orders (actual time=0.016..0.126 rows=873 loops=1)
         Index Cond: ((status = 'pending'::text) AND (ordered_at >= '2025-10-01 00:00:00+09'::timestamp with time zone))
 Execution Time: 0.189 ms
```

```sql
-- 순서를 바꾼 (ordered_at, status)
DROP INDEX o_status_at;
CREATE INDEX o_at_status ON orders (ordered_at, status);

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT count(*) FROM orders WHERE status = 'pending' AND ordered_at >= '2025-10-01';
```

```
 Aggregate (actual time=5.323..5.324 rows=1 loops=1)
   Buffers: shared hit=1 read=341
   ->  Index Only Scan using o_at_status on orders (actual time=0.035..5.251 rows=873 loops=1)
         Index Cond: ((ordered_at >= '2025-10-01 00:00:00+09'::timestamp with time zone) AND (status = 'pending'::text))
 Execution Time: 5.345 ms
```

- 결과도, 두 컬럼도 같은데 읽은 페이지가 8개 대 342개다.
- `(ordered_at, status)`는 10월 이후 **모든 상태**의 주문(약 9만 건)을 훑으면서 `pending`만 골라야 한다. `(status, ordered_at)`는 `pending` 구간의 10월 이후만 읽는다.

### 4) 커버링 인덱스: INCLUDE

6월 이후 환불 금액 합계를 구한다. `amount`가 인덱스에 없으면 테이블을 읽어야 한다.

```sql
DROP INDEX o_at_status;
CREATE INDEX o_status_at ON orders (status, ordered_at);

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT sum(amount) FROM orders WHERE status = 'refunded' AND ordered_at >= '2025-06-01';
```

```
 Aggregate (actual time=9.725..9.726 rows=1 loops=1)
   Buffers: shared hit=5930 read=54
   ->  Bitmap Heap Scan on orders (actual time=1.710..8.044 rows=10372 loops=1)
         Heap Blocks: exact=5930
         ->  Bitmap Index Scan on o_status_at (actual time=1.002..1.002 rows=10372 loops=1)
 Execution Time: 9.749 ms
```

```sql
CREATE INDEX o_status_at_incl ON orders (status, ordered_at) INCLUDE (amount);
VACUUM ANALYZE orders;
-- 같은 쿼리
```

```
 Aggregate (actual time=1.983..1.983 rows=1 loops=1)
   Buffers: shared hit=1 read=76
   ->  Index Only Scan using o_status_at_incl on orders (actual time=0.027..1.157 rows=10372 loops=1)
         Heap Fetches: 0
 Execution Time: 2.003 ms
```

- 테이블 페이지 5,930개를 읽던 것이 인덱스 77개로 줄었다(9.7ms → 2.0ms).
- `amount`는 검색 조건이 아니라 결과에만 쓰이므로 키가 아니라 `INCLUDE`에 넣었다.

### 5) 부분 인덱스

```sql
DROP INDEX o_status_at, o_status_at_incl;
CREATE INDEX o_pending_at ON orders (ordered_at) WHERE status = 'pending';

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
WHERE status = 'pending' ORDER BY ordered_at DESC LIMIT 20;
```

```
 Limit (actual time=0.044..0.081 rows=20 loops=1)
   Buffers: shared hit=20 read=2
   ->  Index Scan Backward using o_pending_at on orders (actual time=0.042..0.076 rows=20 loops=1)
 Execution Time: 0.105 ms
```

- 2번의 복합 인덱스와 같은 성능이다. 차이는 크기에 있다.

| 인덱스 | 크기 |
|---|---|
| `(status, ordered_at) INCLUDE (amount)` | 47 MB |
| `(status, ordered_at)` | 30 MB |
| `(ordered_at) WHERE status = 'pending'` | **240 kB** |

- 부분 인덱스는 `pending` 1만 건만 담아서 복합 인덱스의 0.8% 크기다. 단, 조건이 맞지 않는 쿼리(`status = 'refunded'`)에는 쓸 수 없다.

### 6) 인덱스는 쓰기를 느리게 한다

주문 30만 건을 인덱스가 없는 테이블과 인덱스 4개가 있는 테이블에 각각 넣었다.

```sql
CREATE TABLE ins0 (LIKE orders);
CREATE TABLE ins4 (LIKE orders);
CREATE INDEX ON ins4 (customer_id);
CREATE INDEX ON ins4 (status, ordered_at);
CREATE INDEX ON ins4 (ordered_at);
CREATE INDEX ON ins4 (amount);

INSERT INTO ins0 SELECT * FROM orders WHERE order_id <= 300000;   -- 282 ms
INSERT INTO ins4 SELECT * FROM orders WHERE order_id <= 300000;   -- 3,697 ms
```

- 인덱스 4개가 붙으니 적재가 13배 느려졌다. 읽기 성능을 위해 만든 인덱스는 모두 쓰기 비용으로 돌아온다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **컬럼마다 인덱스를 하나씩 만든다.** 조건과 정렬이 함께 쓰이는 쿼리에는 단일 컬럼 인덱스 여러 개보다 복합 인덱스 하나가 낫다.
- **범위 컬럼을 앞에 둔다.** 같음 조건 컬럼을 앞에, 범위·정렬 컬럼을 뒤에 두자.
- **비슷한 인덱스를 겹쳐 만든다.** `(a)`와 `(a, b)`가 둘 다 있으면 `(a)`는 대개 필요 없다. `(a, b)`가 `a` 조건도 처리한다.
- **인덱스를 만들고 확인하지 않는다.** 실행 계획으로 실제로 쓰이는지, `pg_stat_user_indexes`로 운영에서 쓰이는지 확인하자.

### 실무 메모

- 인덱스 설계는 **쿼리에서 시작한다.** 자주 실행되는 쿼리의 `WHERE`, `ORDER BY`, `SELECT` 컬럼을 모아 인덱스 하나로 처리할 수 있는지 본다.
- 운영 중인 큰 테이블에 인덱스를 만들 때는 `CREATE INDEX CONCURRENTLY`를 쓰자. 쓰기를 막지 않는 대신 더 오래 걸린다.
- 대량 적재 전에 인덱스를 지우고, 적재 후 다시 만드는 편이 빠를 때가 많다(09장).

### 확인 질문

1. `WHERE status = 'pending' AND ordered_at >= ...` 조건에는 `(status, ordered_at)`과 `(ordered_at, status)` 중 무엇이 나은가? 이유는?
2. `INCLUDE`에 넣은 컬럼과 인덱스 키 컬럼은 무엇이 다른가?
3. 부분 인덱스가 작고 빠른 대신 포기하는 것은 무엇인가?
4. 인덱스를 무작정 늘리면 안 되는 이유 두 가지는 무엇인가?
