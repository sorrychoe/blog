# 06. 서브쿼리·CTE·윈도 함수

## Part 1. 방법론 배경

### 개요

- 같은 결과를 내는 SQL은 여러 가지로 쓸 수 있다. `IN`, `EXISTS`, `JOIN`이 그렇고, "고객별 최신 주문" 같은 질문은 상관 서브쿼리, 윈도 함수, `DISTINCT ON`, `LATERAL`로 모두 풀 수 있다.
- 결과가 같아도 **실행 계획은 다르다.** 어떤 방식은 행마다 서브쿼리를 다시 실행하고, 어떤 방식은 한 번 훑고 끝낸다. 결과가 미묘하게 다른 경우도 있다(`NOT IN`과 NULL).

### 활용 분야

- "~한 적이 있는 고객" 같은 존재 여부 조회, 그룹별 최신·최대 행 뽑기, 복잡한 쿼리를 CTE로 나눠 쓰기.

## Part 2. 핵심 개념

### 존재 여부: IN, EXISTS, JOIN

| 방식 | 결과 | 실행 |
|---|---|---|
| `WHERE x IN (SELECT ...)` | 조건을 만족하는 행 하나씩 | Semi Join |
| `WHERE EXISTS (SELECT 1 ...)` | 같음 | Semi Join |
| `JOIN` | 매칭되는 **모든** 조합 → 중복 발생 | Join |

- PostgreSQL은 `IN`과 `EXISTS`를 모두 **Semi Join**(짝을 하나만 찾으면 멈추는 조인)으로 바꿔 실행한다. 둘의 성능은 대개 같다.
- `JOIN`은 한 고객에게 해당 주문이 여러 건이면 고객이 여러 번 나온다. `DISTINCT`로 지우는 것은 비싸고 실수하기 쉽다.

### NOT IN과 NULL

`x NOT IN (1, 2, NULL)`은 `x <> 1 AND x <> 2 AND x <> NULL`이다. `x <> NULL`은 항상 참도 거짓도 아닌 NULL이므로 **전체 조건이 절대 참이 되지 않는다.** 서브쿼리에 NULL이 하나만 섞여도 결과가 0행이 된다.

### 상관 서브쿼리

바깥 쿼리의 값을 참조하는 서브쿼리는 바깥 행마다 다시 실행된다(실행 계획의 `SubPlan`). 바깥이 100만 행이면 100만 번 실행된다.

### CTE의 인라인

PostgreSQL 12부터 `WITH`로 쓴 CTE는 한 번만 참조되면 바깥 쿼리에 **녹아들어(inline)** 함께 최적화된다. `MATERIALIZED`를 붙이면 CTE 결과를 먼저 다 만든 뒤 사용한다. 이때는 바깥의 조건이 CTE 안으로 내려가지 못한다.

## Part 3. 예제

### 코드에 앞서

- `orders(customer_id)` 인덱스에 더해, 고객별 최신 주문 예제를 위해 `(customer_id, ordered_at DESC)` 인덱스를 만든다.

```sql
CREATE INDEX orders_cust_at_idx ON orders (customer_id, ordered_at DESC);
VACUUM ANALYZE orders;
```

### 1) 환불받은 적이 있는 고객: IN, EXISTS, JOIN

```sql
SELECT
  (SELECT count(*) FROM customers c
     WHERE c.customer_id IN (SELECT customer_id FROM orders WHERE status = 'refunded')) AS in_cnt,
  (SELECT count(*) FROM customers c
     WHERE EXISTS (SELECT 1 FROM orders o
                   WHERE o.customer_id = c.customer_id AND o.status = 'refunded')) AS exists_cnt,
  (SELECT count(*) FROM customers c JOIN orders o USING (customer_id)
     WHERE o.status = 'refunded') AS join_cnt;
```

```
 in_cnt | exists_cnt | join_cnt 
--------+------------+----------
  33026 |      33026 |    40041
```

- 환불받은 고객은 33,026명이다. `JOIN`은 환불 주문 수(40,041)만큼 행을 만든다. 질문이 "고객"이라면 `JOIN`은 틀린 답이다.

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT count(*) FROM customers c
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND o.status = 'refunded');
```

```
 Aggregate (actual time=91.325..91.328 rows=1 loops=1)
   ->  Hash Semi Join (actual time=67.919..89.958 rows=33026 loops=1)
         Hash Cond: (c.customer_id = o.customer_id)
         ->  Seq Scan on customers c (actual time=0.006..7.621 rows=100000 loops=1)
         ->  Hash (actual time=67.880..67.882 rows=40041 loops=1)
               ->  Seq Scan on orders o (actual time=0.006..61.955 rows=40041 loops=1)
                     Filter: (status = 'refunded'::text)
 Execution Time: 91.358 ms
```

- `EXISTS`는 상관 서브쿼리처럼 생겼지만 고객마다 다시 실행되지 않는다. 옵티마이저가 **Hash Semi Join** 한 번으로 바꿨다. `IN`도 같은 계획이 나온다.

### 2) NOT IN의 함정

차단 목록에 NULL이 하나 섞여 있다고 하자.

```sql
CREATE TEMP TABLE blocked (customer_id int);
INSERT INTO blocked VALUES (1), (2), (NULL);

SELECT count(*) FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM blocked);
-- 0

SELECT count(*) FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM blocked b WHERE b.customer_id = c.customer_id);
-- 99998
```

- 차단된 고객 2명을 빼면 99,998명이어야 한다. `NOT IN`은 **0명**을 돌려준다. 에러도 경고도 없다.
- "~가 아닌 행"을 찾을 때는 `NOT EXISTS`를 쓰자. NULL에 안전하고, 옵티마이저가 Anti Join으로 효율적으로 실행한다.

### 3) 고객별 최신 주문: 네 가지 방법

모두 99,994행(주문이 있는 고객 수)을 돌려준다.

**① 상관 서브쿼리**

```sql
SELECT count(*) FROM orders o
WHERE o.ordered_at = (SELECT max(o2.ordered_at) FROM orders o2 WHERE o2.customer_id = o.customer_id);
```

```
 Aggregate (actual time=2236.081..2236.083 rows=1 loops=1)
   ->  Seq Scan on orders o (actual time=0.036..2228.655 rows=99994 loops=1)
         Filter: (ordered_at = (SubPlan 2))
         SubPlan 2
           ->  Result (actual time=0.002..0.002 rows=1 loops=1000000)
                 ->  Index Only Scan using orders_cust_at_idx on orders o2 (... loops=1000000)
 Execution Time: 2236.102 ms
```

- 주문 100만 건마다 서브쿼리가 실행됐다(`loops=1000000`). 한 번은 0.002ms로 빠르지만 100만 번이면 2.2초다.

**② 윈도 함수**

```sql
SELECT count(*) FROM (
  SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY ordered_at DESC) AS rn
  FROM orders
) t WHERE rn = 1;
```

```
 Aggregate (actual time=140.417..140.419 rows=1 loops=1)
   ->  Subquery Scan on t (actual time=0.011..137.257 rows=99994 loops=1)
         Filter: (t.rn = 1)
         ->  WindowAgg (actual time=0.010..131.623 rows=99994 loops=1)
               Run Condition: (row_number() OVER (?) <= 1)
               ->  Index Only Scan using orders_cust_at_idx on orders (actual time=0.007..54.987 rows=1000000 loops=1)
 Execution Time: 140.438 ms
```

- 인덱스를 한 번 순서대로 훑으면서 고객마다 번호를 매긴다. 2,236ms → 140ms.
- `Run Condition`은 PostgreSQL 15부터 생긴 최적화로, 고객마다 1번을 넘기면 번호 매기기를 멈춘다.

**③ DISTINCT ON** (PostgreSQL 전용)

```sql
SELECT count(*) FROM (
  SELECT DISTINCT ON (customer_id) * FROM orders ORDER BY customer_id, ordered_at DESC
) t;
-- 71 ms
```

**④ LATERAL**

```sql
SELECT count(*) FROM customers c
CROSS JOIN LATERAL (
  SELECT * FROM orders o WHERE o.customer_id = c.customer_id ORDER BY ordered_at DESC LIMIT 1
) l;
```

```
 Aggregate (actual time=113.252..113.253 rows=1 loops=1)
   ->  Nested Loop (actual time=0.021..109.756 rows=99994 loops=1)
         ->  Seq Scan on customers c (actual time=0.009..6.339 rows=100000 loops=1)
         ->  Limit (actual time=0.001..0.001 rows=1 loops=100000)
               ->  Index Only Scan using orders_cust_at_idx on orders o (... loops=100000)
 Execution Time: 113.276 ms
```

| 방법 | 시간 | 특징 |
|---|---|---|
| 상관 서브쿼리 | 2,236 ms | 주문마다 서브쿼리 실행 |
| 윈도 함수 | 140 ms | 표준 SQL, 순위 2·3위도 쉽게 확장 |
| `DISTINCT ON` | 71 ms | 간결하지만 PostgreSQL 전용 |
| `LATERAL` | 113 ms | 고객마다 인덱스로 1건만 읽음. 고객당 주문이 많을수록 유리 |

- 고객당 주문이 평균 10건이라 세 방법의 차이가 작다. 고객당 주문이 수천 건이라면 `LATERAL`이 가장 유리하다. 필요한 1건만 읽고 나머지는 건너뛰기 때문이다.

### 4) CTE가 최적화를 막을 때

```sql
EXPLAIN (ANALYZE, COSTS OFF)
WITH t AS (SELECT * FROM orders)
SELECT * FROM t WHERE customer_id = 4242;
```

```
 Bitmap Heap Scan on orders (actual time=0.016..0.028 rows=8 loops=1)
   ->  Bitmap Index Scan on orders_cust_at_idx (actual time=0.009..0.009 rows=8 loops=1)
         Index Cond: (customer_id = 4242)
 Execution Time: 0.046 ms
```

```sql
EXPLAIN (ANALYZE, COSTS OFF)
WITH t AS MATERIALIZED (SELECT * FROM orders)
SELECT * FROM t WHERE customer_id = 4242;
```

```
 CTE Scan on t (actual time=0.720..146.506 rows=8 loops=1)
   Filter: (customer_id = 4242)
   Rows Removed by Filter: 999992
   CTE t
     ->  Seq Scan on orders (actual time=0.009..40.789 rows=1000000 loops=1)
 Execution Time: 152.332 ms
```

- 기본 CTE는 바깥 조건이 안으로 내려가 인덱스를 썼다(0.05ms).
- `MATERIALIZED`는 100만 행을 먼저 다 만든 뒤 걸렀다(152ms). PostgreSQL 11 이하에서는 모든 CTE가 이렇게 동작했다. 오래된 버전을 쓴다면 CTE를 서브쿼리로 바꾸는 것만으로 빨라질 수 있다.
- 반대로 비싼 계산을 여러 번 참조할 때는 `MATERIALIZED`로 한 번만 계산하게 하는 편이 낫다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **존재 여부를 `JOIN`으로 확인한다.** 중복 행이 생기고, `DISTINCT`로 지우는 비용이 든다. `EXISTS`를 쓰자.
- **`NOT IN`에 NULL이 섞일 수 있는 서브쿼리를 쓴다.** `NOT EXISTS`로 바꾸자.
- **`SELECT` 절에 상관 서브쿼리를 넣는다.** 행마다 실행된다. 조인이나 윈도 함수로 바꾸자.
- **CTE는 항상 빠르다고(또는 항상 느리다고) 생각한다.** 버전과 `MATERIALIZED` 여부에 따라 다르다. 실행 계획을 확인하자.

### 실무 메모

- "그룹별 상위 N개"는 윈도 함수가 가장 범용적이다. 조인 키 인덱스가 있고 그룹당 행이 많다면 `LATERAL ... LIMIT N`이 훨씬 빠를 수 있다.
- 실행 계획에서 `SubPlan`과 큰 `loops`가 함께 보이면 상관 서브쿼리가 행마다 실행되고 있다는 신호다.

### 확인 질문

1. "환불받은 적이 있는 고객 수"를 `JOIN`으로 세면 왜 틀리는가?
2. `NOT IN` 서브쿼리에 NULL이 하나 있으면 결과가 0행이 되는 이유는 무엇인가?
3. 상관 서브쿼리가 2.2초 걸린 이유를 실행 계획의 어느 숫자로 알 수 있는가?
4. `WITH ... AS MATERIALIZED`가 유리한 경우와 불리한 경우는 언제인가?
