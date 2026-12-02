# 07. 집계·정렬·페이지네이션

## Part 1. 방법론 배경

### 개요

- 목록 화면과 리포트 쿼리는 대부분 `ORDER BY`, `GROUP BY`, `LIMIT/OFFSET`으로 이루어진다. 행을 찾는 것보다 **정렬하고 묶는 것**이 비쌀 때가 많다.
- 정렬과 집계는 메모리(`work_mem`) 안에서 끝나면 빠르지만, 넘치면 디스크를 쓰면서 느려진다. 인덱스가 이미 정렬된 순서를 제공하면 정렬 자체를 건너뛸 수 있다.

### 활용 분야

- 최신순 목록과 무한 스크롤, 순위 쿼리, 대시보드 집계, 대량 데이터 내보내기.

## Part 2. 핵심 개념

### 정렬을 피하는 법: 인덱스 순서

`ORDER BY`가 인덱스 순서와 같으면 정렬 없이 인덱스를 따라 읽는다. `LIMIT`이 있으면 필요한 만큼만 읽고 멈춘다.

### OFFSET 페이지네이션의 문제

`OFFSET 500000 LIMIT 20`은 앞의 50만 행을 **읽고 버린 뒤** 20행을 돌려준다. 페이지가 뒤로 갈수록 느려지고, 그사이 새 행이 들어오면 같은 행이 두 페이지에 나오거나 빠진다.

### 키셋(커서) 페이지네이션

"마지막으로 본 행 다음부터"를 조건으로 쓴다.

```sql
WHERE (ordered_at, order_id) < (:마지막_ordered_at, :마지막_order_id)
ORDER BY ordered_at DESC, order_id DESC
LIMIT 20
```

- 인덱스에서 바로 그 위치로 찾아가므로 몇 번째 페이지든 속도가 같다.
- 정렬 키가 겹칠 수 있으므로 **유일한 컬럼(기본키)을 함께** 넣어 순서를 확정한다.

### 정렬·집계 방식

| 노드 | 동작 | 메모리를 넘으면 |
|---|---|---|
| Sort (`quicksort`) | 메모리 안에서 정렬 | `external merge`로 디스크 사용 |
| Sort (`top-N heapsort`) | `LIMIT N`이 있으면 상위 N개만 유지 | 메모리를 거의 안 씀 |
| HashAggregate | 해시 테이블로 그룹별 집계 | `Batches`가 늘고 디스크 사용 |
| GroupAggregate | 정렬된 입력을 순서대로 집계 | 정렬이 필요하면 그 비용 |

## Part 3. 예제

### 코드에 앞서

- 페이지네이션 예제를 위해 `(ordered_at, order_id)` 인덱스를 만든다.

```sql
CREATE INDEX orders_at_id_idx ON orders (ordered_at, order_id);
VACUUM ANALYZE orders;
```

### 1) 인덱스 순서를 따르는 Top-N

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
ORDER BY ordered_at DESC, order_id DESC LIMIT 20;
```

```
 Limit (actual time=0.040..0.068 rows=20 loops=1)
   ->  Index Scan Backward using orders_at_id_idx on orders (actual time=0.039..0.065 rows=20 loops=1)
 Execution Time: 0.080 ms
```

인덱스가 없는 컬럼으로 정렬하면 전체를 읽어야 한다.

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders ORDER BY amount DESC LIMIT 20;
```

```
 Limit (actual time=235.557..235.562 rows=20 loops=1)
   ->  Sort (actual time=235.556..235.558 rows=20 loops=1)
         Sort Key: amount DESC
         Sort Method: top-N heapsort  Memory: 27kB
         ->  Seq Scan on orders (actual time=0.005..95.105 rows=1000000 loops=1)
 Execution Time: 235.576 ms
```

- 100만 행을 다 읽었지만, `top-N heapsort`로 상위 20개만 유지해서 메모리는 27kB만 썼다.

### 2) OFFSET vs 키셋

25,001번째 페이지(50만 번째 행 이후)를 가져온다.

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
ORDER BY ordered_at DESC, order_id DESC OFFSET 500000 LIMIT 20;
```

```
 Limit (actual time=299.211..299.224 rows=20 loops=1)
   ->  Index Scan Backward using orders_at_id_idx on orders (actual time=0.017..280.576 rows=500020 loops=1)
 Execution Time: 299.244 ms
```

- 인덱스를 쓰지만 50만 20행을 읽고 앞의 50만 행을 버렸다.

앞 페이지의 마지막 행이 `('2024-12-15 17:38:06.104565+09', 13935)`였다면:

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT order_id, ordered_at, amount FROM orders
WHERE (ordered_at, order_id) < ('2024-12-15 17:38:06.104565+09', 13935)
ORDER BY ordered_at DESC, order_id DESC LIMIT 20;
```

```
 Limit (actual time=0.040..0.077 rows=20 loops=1)
   ->  Index Scan Backward using orders_at_id_idx on orders (actual time=0.039..0.071 rows=20 loops=1)
         Index Cond: (ROW(ordered_at, order_id) < ROW('2024-12-15 17:38:06.104565+09'::timestamp with time zone, 13935))
 Execution Time: 0.116 ms
```

- 299ms → 0.12ms. 행 비교 `(a, b) < (x, y)`가 `Index Cond`에 들어가 인덱스에서 바로 그 위치를 찾았다.
- 키셋 방식은 "7번 페이지로 바로 가기"가 어렵다. 무한 스크롤이나 "다음" 버튼처럼 순서대로 넘기는 화면에 맞다.

### 3) 정렬이 메모리를 넘칠 때

`work_mem`은 정렬·해시 작업 하나가 쓸 수 있는 메모리다. 기본값은 4MB다.

```sql
SET work_mem = '4MB';
EXPLAIN (ANALYZE, COSTS OFF) SELECT order_id, amount FROM orders ORDER BY amount;
```

```
 Sort (actual time=790.840..915.755 rows=1000000 loops=1)
   Sort Key: amount
   Sort Method: external merge  Disk: 26384kB
 Execution Time: 957.874 ms
```

```sql
SET work_mem = '128MB';
-- 같은 쿼리
```

```
 Sort (actual time=484.872..648.847 rows=1000000 loops=1)
   Sort Method: quicksort  Memory: 70983kB
 Execution Time: 682.929 ms
```

- 4MB에서는 26MB를 디스크에 쓰며 정렬했고(`external merge`), 128MB에서는 메모리 안에서 끝났다(958ms → 683ms).
- 실행 계획의 `Sort Method`에 `external`, 해시 노드에 `Disk Usage`가 보이면 `work_mem`이 부족하다는 뜻이다.

### 4) GROUP BY의 두 가지 방식

고객별 매출을 구한다(약 10만 그룹).

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT customer_id, sum(amount) FROM orders GROUP BY customer_id;
```

```
 GroupAggregate (actual time=0.029..526.342 rows=99994 loops=1)
   Group Key: customer_id
   ->  Index Scan using orders_customer_id_idx on orders (actual time=0.014..405.121 rows=1000000 loops=1)
 Execution Time: 529.213 ms
```

인덱스를 쓰지 못하게 해서 해시 집계와 비교하면:

```
 HashAggregate (actual time=439.371..675.412 rows=99994 loops=1)
   Group Key: customer_id
   Batches: 21  Memory Usage: 8249kB  Disk Usage: 27616kB
   ->  Seq Scan on orders (actual time=0.021..70.280 rows=1000000 loops=1)
 Execution Time: 684.894 ms
```

- 그룹이 10만 개라 해시 테이블이 `work_mem` 4MB를 넘었다. 21개 배치로 나눠 27MB를 디스크에 썼다.
- 옵티마이저는 이미 `customer_id` 순서인 인덱스를 따라 읽으며 집계하는 GroupAggregate를 골랐다. 정렬도 해시 테이블도 필요 없다.

### 5) COUNT(DISTINCT)

```sql
SELECT count(DISTINCT customer_id) FROM orders;               -- 39 ms
SELECT count(*) FROM (SELECT DISTINCT customer_id FROM orders) t;   -- 172 ms
```

- 같은 결과지만 이 데이터에서는 `count(DISTINCT ...)`가 더 빨랐다. 이미 정렬된 인덱스만 읽고(Index Only Scan) 바로 셌기 때문이다.
- 반대로 정렬된 입력이 없으면 `count(DISTINCT)`는 내부에서 정렬을 하므로 느려질 수 있다. 일반 규칙은 없다. 두 방식 모두 실행 계획을 보고 고르자.

## Part 4. 이론과 실무

### 자주 하는 실수

- **깊은 페이지까지 OFFSET을 쓴다.** 페이지가 뒤로 갈수록 느려진다. 순서대로 넘기는 화면은 키셋 방식으로 바꾸자.
- **정렬 키가 유일하지 않다.** `ORDER BY created_at`만 쓰면 같은 시각의 행 순서가 실행마다 바뀌어 페이지 사이에서 행이 빠지거나 겹친다. 기본키를 함께 넣자.
- **`work_mem`을 서버 전체에서 크게 올린다.** 쿼리 하나가 정렬·해시 노드마다 `work_mem`을 쓰고, 동시 접속이 많으면 곱해진다. 무거운 배치 쿼리에서만 세션 단위로 올리자.
- **전체 개수(`count(*)`)를 페이지마다 다시 센다.** 큰 테이블의 정확한 개수는 비싸다. 필요하면 캐시하거나 "약 N건"으로 보여 주자.

### 실무 메모

- 목록 화면은 대개 **필터 + 정렬 + LIMIT** 조합이다. 03장의 복합 인덱스(같음 조건 → 정렬 컬럼 → 기본키)를 맞추면 정렬 없이 처리할 수 있다.
- 대량 데이터를 내보낼 때도 키셋 방식으로 나눠 읽으면 한 번에 거대한 정렬을 하지 않아도 된다.

### 확인 질문

1. `OFFSET 500000 LIMIT 20`이 느린 이유는 무엇인가?
2. 키셋 페이지네이션에서 정렬 키에 기본키를 함께 넣는 이유는 무엇인가?
3. 실행 계획에서 `Sort Method: external merge`가 보이면 무엇을 의심해야 하는가?
4. 옵티마이저가 `GROUP BY`에 HashAggregate 대신 GroupAggregate를 고른 이유는 무엇인가?
