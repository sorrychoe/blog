# 05. 조인

## Part 1. 방법론 배경

### 개요

- 조인은 SQL에서 가장 비싼 연산이 되기 쉽다. 같은 조인이라도 데이터베이스는 세 가지 알고리즘 중 하나를 골라 실행하고, 어느 것을 고르느냐에 따라 성능이 크게 달라진다.
- 옵티마이저는 **각 테이블에서 몇 행이 나올지(카디널리티)**를 추정해서 알고리즘과 조인 순서를 정한다. 그래서 조인 성능 문제의 상당수는 행 수 추정이 틀린 데서 시작한다.

### 활용 분야

- 여러 테이블을 묶는 리포트 쿼리, 느린 조인 진단, 인덱스가 조인에 쓰이는지 확인.

## Part 2. 핵심 개념

### 세 가지 조인 알고리즘

| 알고리즘 | 동작 | 유리한 경우 |
|---|---|---|
| **Nested Loop** | 바깥 테이블의 행마다 안쪽 테이블을 찾는다 | 바깥 행이 적고, 안쪽에 조인 키 인덱스가 있을 때 |
| **Hash Join** | 작은 쪽으로 해시 테이블을 만들고, 큰 쪽을 훑으며 찾는다 | 양쪽이 크고 같음(`=`) 조인일 때 |
| **Merge Join** | 양쪽을 조인 키로 정렬해 두고 지퍼처럼 맞춘다 | 양쪽이 이미 정렬되어 있을 때(인덱스, ORDER BY) |

### Nested Loop의 비용

$$
\text{비용} \approx (\text{바깥 행 수}) \times (\text{안쪽에서 한 번 찾는 비용})
$$

바깥 행이 10개면 빠르지만 10만 개면 안쪽 탐색을 10만 번 한다. 옵티마이저가 바깥 행 수를 **실제보다 훨씬 적게** 추정하면 Nested Loop를 잘못 고를 수 있다.

### 실행 계획에서 볼 것

- 조인 노드의 종류(`Nested Loop`, `Hash Join`, `Merge Join`)
- 안쪽 노드의 `loops` 값. Nested Loop 안쪽은 `loops`가 바깥 행 수만큼 나온다
- 각 입력의 예상 rows와 실제 rows

## Part 3. 예제

### 코드에 앞서

- `orders(customer_id)`에 인덱스가 있다. 고객 테이블은 기본키(`customer_id`)로 찾을 수 있다.

### 1) 고객 한 명: Nested Loop

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT c.region, o.order_id, o.amount
FROM customers c JOIN orders o USING (customer_id)
WHERE c.customer_id = 4242;
```

```
 Nested Loop (actual time=0.077..0.137 rows=8 loops=1)
   ->  Index Scan using customers_pkey on customers c (actual time=0.049..0.049 rows=1 loops=1)
         Index Cond: (customer_id = 4242)
   ->  Bitmap Heap Scan on orders o (actual time=0.024..0.081 rows=8 loops=1)
         Recheck Cond: (customer_id = 4242)
         ->  Bitmap Index Scan on orders_customer_id_idx (actual time=0.018..0.018 rows=8 loops=1)
 Execution Time: 0.210 ms
```

- 바깥(고객)이 1행이라 안쪽(주문)을 인덱스로 한 번만 찾으면 된다. Nested Loop가 가장 좋은 선택이다.

### 2) 전체 집계: Hash Join

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT c.region, sum(o.amount)
FROM orders o JOIN customers c USING (customer_id)
GROUP BY c.region;
```

```
 HashAggregate (actual time=606.250..606.255 rows=5 loops=1)
   ->  Hash Join (actual time=25.477..431.412 rows=1000000 loops=1)
         Hash Cond: (o.customer_id = c.customer_id)
         ->  Seq Scan on orders o (actual time=0.011..64.997 rows=1000000 loops=1)
         ->  Hash (actual time=24.733..24.734 rows=100000 loops=1)
               Buckets: 131072  Batches: 1  Memory Usage: 5321kB
               ->  Seq Scan on customers c (actual time=1.514..9.396 rows=100000 loops=1)
 Execution Time: 606.447 ms
```

- 작은 쪽(고객 10만 행)으로 해시 테이블(5MB)을 만들고, 주문 100만 행을 한 번 훑으며 붙인다.
- `Batches: 1`은 해시 테이블이 메모리(`work_mem`)에 다 들어갔다는 뜻이다. 2 이상이면 디스크로 나눠 처리한 것이라 느려진다.

### 3) 정렬된 입력: Merge Join

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT c.customer_id, c.region, o.order_id
FROM customers c JOIN orders o USING (customer_id)
ORDER BY c.customer_id LIMIT 100000;
```

```
 Limit (actual time=0.020..86.659 rows=100000 loops=1)
   ->  Merge Join (actual time=0.019..79.540 rows=100000 loops=1)
         Merge Cond: (c.customer_id = o.customer_id)
         ->  Index Scan using customers_pkey on customers c (actual time=0.005..2.252 rows=10034 loops=1)
         ->  Index Scan using orders_customer_id_idx on orders o (actual time=0.009..65.098 rows=100000 loops=1)
 Execution Time: 90.267 ms
```

- 양쪽 인덱스가 이미 `customer_id` 순서라서 정렬 없이 맞춰 나간다. `ORDER BY`도 그대로 만족하고, `LIMIT`에 도달하면 바로 멈춘다(고객 10,034명까지만 읽었다).

### 4) 큰 조인을 Nested Loop로 하면

2번과 같은 쿼리를 Hash Join과 Merge Join을 끄고 실행해 본다.

```sql
SET enable_hashjoin = off;
SET enable_mergejoin = off;
-- 2번과 같은 쿼리
```

```
 HashAggregate (actual time=968.508..968.511 rows=5 loops=1)
   ->  Nested Loop (actual time=0.279..781.148 rows=1000000 loops=1)
         ->  Seq Scan on customers c (actual time=0.267..7.284 rows=100000 loops=1)
         ->  Index Scan using orders_customer_id_idx on orders o (actual time=0.001..0.006 rows=10 loops=100000)
               Index Cond: (customer_id = c.customer_id)
 Execution Time: 968.574 ms
```

- 안쪽 인덱스 탐색이 `loops=100000`, 10만 번 반복됐다. 606ms → 969ms로 느려졌다.
- 차이가 1.6배에 그친 것은 이 실험의 데이터(약 90MB)가 모두 메모리에 있기 때문이다. 데이터가 메모리보다 크면 10만 번의 탐색이 각각 디스크 무작위 읽기가 되어 차이가 수십~수백 배로 벌어진다.

### 5) 행 수 추정이 틀리면

고객 번호가 10의 배수인 고객의 매출을 구한다. 실제로는 고객의 10%(1만 명)다.

```sql
EXPLAIN ANALYZE
SELECT sum(o.amount) FROM customers c JOIN orders o USING (customer_id)
WHERE c.customer_id % 10 = 0;
```

```
 Aggregate  (cost=21422.19..21422.20 rows=1 width=32) (actual time=93.626..93.627 rows=1 loops=1)
   ->  Nested Loop  (cost=0.42..21409.68 rows=5000 width=8) (actual time=0.400..85.234 rows=99997 loops=1)
         ->  Seq Scan on customers c  (cost=0.00..2874.00 rows=500 width=4) (actual time=0.388..6.563 rows=10000 loops=1)
               Filter: ((customer_id % 10) = 0)
         ->  Index Scan using orders_customer_id_idx on orders o  (cost=0.42..36.96 rows=11 width=12) (actual time=0.002..0.007 rows=10 loops=10000)
 Execution Time: 93.663 ms
```

- `customer_id % 10 = 0`이라는 식에는 통계가 없어서 옵티마이저는 기본값(0.5%)으로 **500명**이라고 추정했다. 실제는 1만 명, 20배 차이다.
- 500명이라면 Nested Loop가 맞는 선택이다. 그래서 Nested Loop를 골랐다.

식을 컬럼으로 만들어 통계를 쌓으면 추정이 바로잡힌다.

```sql
ALTER TABLE customers ADD COLUMN bucket int GENERATED ALWAYS AS (customer_id % 10) STORED;
ANALYZE customers;
-- WHERE c.bucket = 0 으로 같은 쿼리
```

```
 Aggregate  (actual time=171.038..171.040 rows=1 loops=1)
   ->  Hash Join  (cost=2332.96..23265.07 rows=98370 width=8) (actual time=6.718..162.423 rows=99997 loops=1)
         ->  Seq Scan on orders o  (actual time=0.008..53.897 rows=1000000 loops=1)
         ->  Hash  (actual time=6.694..6.695 rows=10000 loops=1)
               ->  Seq Scan on customers c  (cost=0.00..2210.00 rows=9837 width=4) (actual time=0.008..5.843 rows=10000 loops=1)
 Execution Time: 171.072 ms
```

- 추정이 9,837명으로 정확해지자 옵티마이저는 Hash Join으로 바꿨다.
- **그런데 더 느려졌다**(94ms → 171ms). 데이터가 메모리에 있어서 인덱스 탐색 1만 번이 주문 100만 행 전체 스캔보다 쌌기 때문이다. 옵티마이저의 비용 모델은 기본적으로 디스크 읽기를 가정하므로, 모든 데이터가 메모리에 있는 환경에서는 이렇게 어긋날 수 있다.
- 교훈은 두 가지다. 추정이 틀린 곳은 계획이 바뀌는 지점이므로 반드시 찾아야 하고, 계획을 바꾼 뒤에는 **실제로 빨라졌는지 다시 재야** 한다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **조인 키에 인덱스가 없다.** 외래키 컬럼(`orders.customer_id`)에는 PostgreSQL이 인덱스를 자동으로 만들어 주지 않는다. 직접 만들어야 Nested Loop와 Merge Join에 쓸 수 있다.
- **조인 키의 타입이 다르다.** `int`와 `bigint`, `varchar`와 `text`처럼 타입이 다르면 형변환 때문에 인덱스를 못 쓸 수 있다(04장).
- **`enable_*` 설정으로 문제를 덮는다.** 진단용으로만 쓰자. 운영 쿼리에 고정하면 데이터 분포가 바뀌었을 때 오히려 느려진다.
- **추정 오류를 방치한다.** 조인이 여러 단계로 이어지면 앞 단계의 추정 오류가 곱해져서 커진다.

### 실무 메모

- 조인이 느리면 **조인 노드 바로 아래 두 입력의 예상 rows와 실제 rows**부터 본다.
- 추정이 틀린 원인은 대개 통계가 없는 식(함수, 연산), 오래된 통계, 상관된 컬럼이다(08장).
- Hash Join의 `Batches`가 1보다 크면 `work_mem`을 세션 단위로 늘려 볼 수 있다. 서버 전체 설정을 크게 올리면 동시 쿼리가 많을 때 메모리가 부족해진다.
- 메모리에 데이터가 대부분 올라가는 서버(SSD + 큰 메모리)라면 `random_page_cost`를 기본값 4에서 1.1~2 정도로 낮추는 것을 검토한다. 5번 같은 어긋남이 줄어든다.

### 확인 질문

1. Nested Loop가 유리한 조건과 불리한 조건은 무엇인가?
2. Hash Join 노드의 `Batches: 1`은 무엇을 뜻하는가?
3. 5번 예제에서 옵티마이저가 Nested Loop를 고른 이유는 무엇인가?
4. 추정을 바로잡았는데 오히려 느려진 이유는 무엇인가?
