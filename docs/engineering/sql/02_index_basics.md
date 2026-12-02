# 02. 인덱스의 원리

## Part 1. 방법론 배경

### 개요

- 인덱스는 책 뒤의 찾아보기와 같다. 원하는 값이 테이블의 어디에 있는지 빠르게 알려 준다.
- 하지만 인덱스가 있다고 항상 쓰이지는 않는다. 옵티마이저는 **조건에 맞는 행이 얼마나 많은지(선택도)**와 **그 행들이 디스크에 어떻게 흩어져 있는지**를 따져서 인덱스를 쓸지 말지 정한다.

### 활용 분야

- "인덱스가 있는데 왜 안 타는가"에 답하기, 인덱스를 만들 컬럼 고르기, 스캔 방식별 성능 이해.

## Part 2. 핵심 개념

### B-tree 인덱스

- PostgreSQL의 기본 인덱스다. 값이 **정렬된 상태**로 트리에 저장되고, 잎 노드에는 값과 그 행의 위치(TID)가 있다.
- 정렬되어 있으므로 `=`, `<`, `>`, `BETWEEN`, `ORDER BY`, 앞쪽 일치 `LIKE`에 쓸 수 있다.
- 100만 행이어도 트리 깊이는 3~4단계라 원하는 값을 몇 번의 페이지 읽기로 찾는다.

### 선택도

$$
\text{선택도} = \frac{\text{조건에 맞는 행 수}}{\text{전체 행 수}}
$$

- 선택도가 낮을수록(조건에 맞는 행이 적을수록) 인덱스가 유리하다.
- 선택도가 높으면 인덱스로 위치를 하나씩 찾아가는 것보다 테이블을 순서대로 다 읽는 편이 빠르다. 인덱스를 거치면 테이블 페이지를 **무작위로** 읽게 되기 때문이다.

### 네 가지 스캔 방식

| 스캔 | 동작 | 언제 |
|---|---|---|
| Seq Scan | 테이블 전체를 순서대로 읽는다 | 많은 행이 필요할 때, 인덱스가 없을 때 |
| Index Scan | 인덱스 순서대로 하나씩 테이블을 찾아간다 | 적은 행, 또는 정렬 순서가 필요할 때 |
| Bitmap Scan | 인덱스로 위치를 모은 뒤 페이지 순서대로 한 번에 읽는다 | 중간 정도의 행 수, 위치가 흩어져 있을 때 |
| Index Only Scan | 테이블을 읽지 않고 인덱스만으로 답한다 | 필요한 컬럼이 모두 인덱스에 있을 때 |

### 물리적 정렬도(correlation)

`pg_stats.correlation`은 컬럼 값의 순서와 테이블에 실제로 저장된 순서가 얼마나 일치하는지를 −1~1로 나타낸다. 1에 가까우면 인덱스 순서대로 읽어도 테이블 페이지를 거의 순서대로 읽게 되므로 Index Scan이 유리하다.

## Part 3. 예제

### 코드에 앞서

- 주문 상태(`status`) 분포는 다음과 같다.

```sql
SELECT status, count(*), round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct
FROM orders GROUP BY 1 ORDER BY 2 DESC;
```

```
  status  | count  |  pct  
----------+--------+-------
 paid     | 949885 | 94.99
 refunded |  40041 |  4.00
 pending  |  10074 |  1.01
```

### 1) 같은 인덱스, 다른 선택

```sql
CREATE INDEX orders_status_idx ON orders (status);
ANALYZE orders;

EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE status = 'pending';
```

```
 Index Scan using orders_status_idx on orders (actual time=0.062..58.981 rows=10074 loops=1)
   Index Cond: (status = 'pending'::text)
 Execution Time: 59.503 ms
```

```sql
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE status = 'paid';
```

```
 Seq Scan on orders (actual time=0.027..104.802 rows=949885 loops=1)
   Filter: (status = 'paid'::text)
   Rows Removed by Filter: 50115
 Execution Time: 140.943 ms
```

- `pending`(1%)은 인덱스를 쓰고, `paid`(95%)는 같은 인덱스가 있어도 Seq Scan을 골랐다.
- 옵티마이저가 틀린 것일까? 인덱스를 강제로 쓰게 해서 비교해 보자.

```sql
SET enable_seqscan = off;
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE status = 'paid';
RESET enable_seqscan;
```

```
 Bitmap Heap Scan on orders (actual time=29.543..134.068 rows=949885 loops=1)
   Recheck Cond: (status = 'paid'::text)
   Heap Blocks: exact=8307
   ->  Bitmap Index Scan on orders_status_idx (actual time=28.467..28.468 rows=949885 loops=1)
 Execution Time: 168.689 ms
```

- 인덱스를 쓰니 오히려 느리다(141ms → 169ms). 어차피 테이블의 거의 모든 페이지(8,307개)를 읽어야 하는데, 인덱스를 읽는 비용이 추가됐기 때문이다.
- **선택도가 높은 조건에는 인덱스가 도움이 되지 않는다.** 이런 컬럼만으로 된 인덱스는 만들 가치가 낮다.

### 2) 저장 순서가 스캔 방식을 바꾼다

```sql
SELECT attname, correlation FROM pg_stats
WHERE tablename = 'orders' AND attname IN ('order_id', 'customer_id', 'ordered_at');
```

```
   attname   | correlation  
-------------+--------------
 ordered_at  | 0.0026325162
 order_id    |            1
 customer_id | -0.010667281
```

- `order_id`는 삽입 순서대로 저장되어 correlation이 1이다. `customer_id`와 `ordered_at`은 무작위로 흩어져 있다.

비슷한 수(약 5,000행)를 범위로 조회해 보자.

```sql
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM orders WHERE order_id BETWEEN 100000 AND 105000;
```

```
 Index Scan using orders_pkey on orders (actual time=0.030..0.616 rows=5001 loops=1)
   Index Cond: ((order_id >= 100000) AND (order_id <= 105000))
   Buffers: shared hit=46 read=16
 Execution Time: 0.815 ms
```

```sql
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT * FROM orders WHERE customer_id BETWEEN 10000 AND 10500;
```

```
 Bitmap Heap Scan on orders (actual time=0.848..4.937 rows=4968 loops=1)
   Recheck Cond: ((customer_id >= 10000) AND (customer_id <= 10500))
   Heap Blocks: exact=3762
   Buffers: shared hit=3762 read=9
   ->  Bitmap Index Scan on orders_customer_id_idx (actual time=0.410..0.410 rows=4968 loops=1)
 Execution Time: 5.154 ms
```

- 행 수는 비슷한데 읽은 페이지가 62개 대 3,771개다. `order_id`는 연속된 행이 몇 개 페이지에 모여 있고, `customer_id`는 거의 행마다 다른 페이지에 흩어져 있다.
- 흩어진 행에는 옵티마이저가 Bitmap Scan을 골랐다. 위치를 먼저 다 모아서 페이지 순서대로 한 번씩만 읽기 위해서다.

### 3) 테이블을 읽지 않는 Index Only Scan

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT count(*) FROM orders WHERE customer_id BETWEEN 10000 AND 10500;
```

```
 Aggregate (actual time=0.825..0.825 rows=1 loops=1)
   ->  Index Only Scan using orders_customer_id_idx on orders (actual time=0.020..0.496 rows=4968 loops=1)
         Index Cond: ((customer_id >= 10000) AND (customer_id <= 10500))
         Heap Fetches: 0
 Execution Time: 0.849 ms
```

- 같은 조건인데 `SELECT *` 대신 `count(*)`만 구하니, 인덱스만 읽고 끝났다(5.2ms → 0.85ms).
- `Heap Fetches: 0`은 테이블을 한 번도 확인하지 않았다는 뜻이다. PostgreSQL은 페이지가 모든 트랜잭션에 보이는 상태인지(visibility map)를 확인해야 하는데, `VACUUM`이 잘 돌고 있으면 테이블을 건너뛸 수 있다(09장).

### 4) 인덱스의 크기

```sql
SELECT pg_size_pretty(pg_relation_size('orders')) AS tbl,
       pg_size_pretty(pg_relation_size('orders_customer_id_idx')) AS idx;
--  tbl   |  idx
-- 65 MB  | 9088 kB
```

- 정수 컬럼 하나짜리 인덱스가 테이블의 14% 크기다. 인덱스도 공간과 메모리를 차지한다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **모든 컬럼에 인덱스를 만든다.** 선택도가 높은 컬럼(상태값, 성별 등) 단독 인덱스는 거의 쓰이지 않고, 쓰기만 느리게 만든다(03장).
- **인덱스를 강제로 쓰게 만든다.** `enable_seqscan = off`는 진단용이다. 운영 쿼리에 쓰면 데이터가 바뀌었을 때 큰 손해를 본다.
- **`SELECT *`를 습관처럼 쓴다.** 필요한 컬럼만 가져오면 Index Only Scan이 가능해질 수 있다.
- **행 수만 보고 판단한다.** 같은 5,000행이라도 흩어진 정도에 따라 읽는 페이지 수가 60배 차이 난다. `BUFFERS`를 함께 보자.

### 실무 메모

- 상태값처럼 분포가 치우친 컬럼에서 **소수 값만** 자주 조회한다면 부분 인덱스(`WHERE status = 'pending'`)가 훨씬 작고 효과적이다(03장).
- 쓰이지 않는 인덱스는 `pg_stat_user_indexes.idx_scan`이 0으로 남는다. 주기적으로 확인해서 정리하자.

### 확인 질문

1. 같은 인덱스가 `pending`에는 쓰이고 `paid`에는 쓰이지 않은 이유는 무엇인가?
2. 비슷한 행 수를 조회했는데 읽은 페이지 수가 62개와 3,771개로 다른 이유는 무엇인가?
3. Index Only Scan이 가능하려면 어떤 조건이 필요한가?
