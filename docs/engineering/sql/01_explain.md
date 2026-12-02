# 01. 실행 계획 읽기

## Part 1. 방법론 배경

### 개요

- SQL은 **무엇을** 원하는지만 적는 언어다. **어떻게** 가져올지는 데이터베이스의 옵티마이저가 정한다. 그 결정을 보여 주는 것이 **실행 계획**이다.
- 느린 쿼리를 고치는 첫 단계는 쿼리를 바꾸는 것이 아니라, 데이터베이스가 그 쿼리를 어떻게 실행했는지 보는 것이다.

### 실행 계획을 보지 않으면

- "인덱스를 걸면 빨라지겠지" 하고 인덱스를 추가했는데 쓰이지 않는다.
- 쿼리를 이리저리 바꿔 보다가 우연히 빨라지면, 왜 빨라졌는지 모른 채 넘어간다. 데이터가 늘면 다시 느려진다.

### 활용 분야

- 느린 쿼리 원인 분석, 인덱스 효과 확인, 쿼리 수정 전후 비교, 배포 전 성능 점검.

## Part 2. 핵심 개념

### EXPLAIN과 EXPLAIN ANALYZE

| 명령 | 실행 여부 | 보여 주는 것 |
|---|---|---|
| `EXPLAIN` | 실행하지 않음 | 옵티마이저의 **추정**(비용, 예상 행 수) |
| `EXPLAIN ANALYZE` | **실제로 실행** | 추정 + **실측**(실제 시간, 실제 행 수, 반복 횟수) |
| `EXPLAIN (ANALYZE, BUFFERS)` | 실제로 실행 | 위 내용 + 읽은 페이지(8KB 블록) 수 |

### 계획 노드의 숫자

```
Seq Scan on orders  (cost=0.00..20807.00 rows=11 width=33) (actual time=0.287..62.751 rows=8 loops=1)
```

| 항목 | 의미 |
|---|---|
| `cost=0.00..20807.00` | 시작 비용..전체 비용. 옵티마이저가 쓰는 **상대 단위**이지 밀리초가 아니다 |
| `rows=11` (앞) | 예상 행 수 |
| `width=33` | 한 행의 평균 크기(바이트) |
| `actual time=0.287..62.751` | 첫 행까지..마지막 행까지 걸린 시간(ms) |
| `rows=8` (뒤) | 실제 행 수 |
| `loops=1` | 이 노드가 실행된 횟수. 시간과 행 수는 **한 번 기준**이다 |

### 계획 트리 읽는 순서

- **안쪽(들여쓰기가 깊은 곳)에서 바깥쪽으로, 같은 깊이에서는 위에서 아래로** 읽는다.
- 각 노드의 actual time은 **자식 노드의 시간을 포함한 누적값**이다.

### 가장 먼저 찾을 것

예상 rows와 실제 rows가 **10배 이상 어긋난 노드**다. 옵티마이저는 예상 행 수로 조인 방법과 순서를 고르므로, 추정이 틀린 곳에서 나쁜 계획이 시작된다.

## Part 3. 예제

### 코드에 앞서

- [README](README.md)의 스크립트로 만든 데이터(고객 10만 명, 주문 100만 건)를 쓴다. 이 시점에는 기본키 인덱스만 있다.
- 시간을 안정적으로 비교하기 위해 병렬 쿼리는 끈다.

```sql
SET max_parallel_workers_per_gather = 0;
```

### 1) EXPLAIN: 실행하지 않고 계획만 보기

```sql
EXPLAIN SELECT * FROM orders WHERE customer_id = 4242;
```

```
 Seq Scan on orders  (cost=0.00..20807.00 rows=11 width=33)
   Filter: (customer_id = 4242)
```

- `Seq Scan`: 테이블 전체를 처음부터 끝까지 읽는다. `customer_id`에 인덱스가 없기 때문이다.
- 옵티마이저는 11행이 나올 것으로 예상했다.

### 2) EXPLAIN ANALYZE: 실제로 실행하고 측정하기

```sql
EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 4242;
```

```
 Seq Scan on orders  (cost=0.00..20807.00 rows=11 width=33) (actual time=0.287..62.751 rows=8 loops=1)
   Filter: (customer_id = 4242)
   Rows Removed by Filter: 999992
 Planning Time: 0.025 ms
 Execution Time: 62.768 ms
```

- 실제로는 8행이 나왔다. 추정(11)이 꽤 정확하다.
- 문제는 `Rows Removed by Filter: 999992`다. 8건을 찾으려고 100만 건을 읽고 거의 다 버렸다. **읽은 행에 비해 남은 행이 극히 적으면 인덱스가 필요하다는 신호다.**

### 3) 인덱스를 만든 뒤 다시 보기

```sql
CREATE INDEX orders_customer_id_idx ON orders (customer_id);
ANALYZE orders;

EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM orders WHERE customer_id = 4242;
```

```
 Bitmap Heap Scan on orders  (cost=4.51..47.45 rows=11 width=33) (actual time=0.057..0.071 rows=8 loops=1)
   Recheck Cond: (customer_id = 4242)
   Heap Blocks: exact=8
   Buffers: shared hit=8 read=3
   ->  Bitmap Index Scan on orders_customer_id_idx  (cost=0.00..4.51 rows=11 width=0) (actual time=0.049..0.050 rows=8 loops=1)
         Index Cond: (customer_id = 4242)
         Buffers: shared read=3
 Planning Time: 0.232 ms
 Execution Time: 0.097 ms
```

- 실행 시간이 62.8ms에서 0.1ms로 줄었다.
- 안쪽의 **Bitmap Index Scan**이 먼저 실행되어 인덱스에서 조건에 맞는 행의 위치를 모으고, 바깥의 **Bitmap Heap Scan**이 그 위치의 테이블 블록 8개만 읽는다.
- `Buffers`는 읽은 페이지 수다. `shared hit`는 메모리 캐시에서 찾은 것, `read`는 디스크(또는 OS 캐시)에서 읽은 것이다. 처음 실행하면 `read`가, 다시 실행하면 `hit`가 많다. **시간보다 버퍼 수가 더 안정적인 비교 기준이다.**

### 4) 계획 트리 읽기

2025년 11월 이후 주문의 지역별 매출을 구한다.

```sql
EXPLAIN ANALYZE
SELECT c.region, count(*) AS n, sum(o.amount) AS revenue
FROM orders o JOIN customers c USING (customer_id)
WHERE o.ordered_at >= '2025-11-01'
GROUP BY c.region;
```

```
 HashAggregate  (actual time=119.307..119.312 rows=5 loops=1)
   Group Key: c.region
   ->  Hash Join  (actual time=19.701..109.751 rows=42816 loops=1)
         Hash Cond: (o.customer_id = c.customer_id)
         ->  Seq Scan on orders o  (actual time=0.009..70.834 rows=42816 loops=1)
               Filter: (ordered_at >= '2025-11-01 00:00:00+09'::timestamp with time zone)
               Rows Removed by Filter: 957184
         ->  Hash  (actual time=19.651..19.652 rows=100000 loops=1)
               ->  Seq Scan on customers c  (actual time=0.005..9.113 rows=100000 loops=1)
 Execution Time: 119.343 ms
```

(가독성을 위해 cost는 생략했다.)

1. `customers`를 전부 읽어(9ms) 해시 테이블을 만든다(Hash, 누적 19.7ms).
2. `orders`를 전부 읽으며 11월 이후 주문만 남긴다(42,816행, 70.8ms).
3. 남은 주문마다 해시 테이블에서 고객을 찾아 붙인다(Hash Join).
4. 지역별로 묶어 합계를 낸다(HashAggregate, 5행).

전체 119ms 중 70ms가 `orders` 전체 스캔에서 나왔다. 전체의 4%만 필요한데 100만 행을 다 읽었으니, 고칠 곳은 여기다.

### 5) 추정과 실측이 어긋나는 곳

하루치 주문 수를 이렇게 세었다고 하자.

```sql
EXPLAIN ANALYZE
SELECT count(*) FROM orders
WHERE date_trunc('day', ordered_at) = '2025-01-15';
```

```
 Aggregate  (actual time=204.173..204.175 rows=1 loops=1)
   ->  Seq Scan on orders  (cost=0.00..23307.00 rows=5000 width=0) (actual time=0.057..203.972 rows=1429 loops=1)
         Filter: (date_trunc('day'::text, ordered_at) = '2025-01-15 00:00:00+09'::timestamp with time zone)
         Rows Removed by Filter: 998571
 Execution Time: 204.194 ms
```

- 추정은 5,000행, 실제는 1,429행이다. 옵티마이저는 `date_trunc(...)` 결과에 대한 통계가 없어서 기본 선택도(0.5%)로 짐작했다.
- 컬럼을 함수로 감싸면 **통계도 못 쓰고 인덱스도 못 쓴다**(04장).

컬럼을 그대로 두고 범위 조건으로 바꾸면 달라진다.

```sql
CREATE INDEX orders_ordered_at_idx ON orders (ordered_at);
ANALYZE orders;

EXPLAIN ANALYZE
SELECT count(*) FROM orders
WHERE ordered_at >= '2025-01-15' AND ordered_at < '2025-01-16';
```

```
 Aggregate  (actual time=0.309..0.310 rows=1 loops=1)
   ->  Index Only Scan using orders_ordered_at_idx on orders  (cost=0.42..50.84 rows=1521 width=0) (actual time=0.046..0.239 rows=1429 loops=1)
         Index Cond: ((ordered_at >= '2025-01-15 00:00:00+09'::timestamp with time zone) AND (ordered_at < '2025-01-16 00:00:00+09'::timestamp with time zone))
         Heap Fetches: 0
 Execution Time: 0.339 ms
```

- 추정(1,521)이 실제(1,429)에 가까워졌고, 시간은 204ms에서 0.34ms가 되었다.
- `Index Only Scan`에 `Heap Fetches: 0`이면 테이블은 아예 읽지 않고 인덱스만으로 답을 냈다는 뜻이다.

## Part 4. 이론과 실무

### 실행 계획 점검 순서

1. `EXPLAIN (ANALYZE, BUFFERS)`로 실제 시간과 버퍼를 본다.
2. 시간이 가장 많이 걸린 노드를 찾는다. 누적값이므로 자식 노드의 시간을 빼고 본다.
3. 그 노드의 **예상 rows와 실제 rows**를 비교한다.
4. `Rows Removed by Filter`가 결과 행보다 훨씬 많은지 본다 → 인덱스 후보.
5. `loops`가 큰 노드는 actual time × loops가 실제 소요 시간이다.

### 자주 하는 실수

- **cost를 시간으로 읽는다.** cost는 계획끼리 비교하기 위한 상대 단위다. 시간은 `actual time`을 본다.
- **운영 DB에서 무심코 `EXPLAIN ANALYZE`를 돌린다.** 쿼리가 실제로 실행된다. 쓰기 쿼리는 트랜잭션으로 감싸고 롤백하자.

  ```sql
  BEGIN;
  EXPLAIN ANALYZE DELETE FROM orders WHERE status = 'pending';
  ROLLBACK;
  ```

- **한 번만 재고 결론 낸다.** 첫 실행은 캐시가 비어 있어 느리다. 몇 번 돌려 보거나 `BUFFERS`로 비교하자.
- **작은 개발 DB의 계획을 믿는다.** 데이터가 적으면 인덱스가 있어도 Seq Scan을 고른다. 운영과 비슷한 규모로 확인해야 한다.
- **`loops`를 무시한다.** `actual time=0.01`이어도 `loops=100000`이면 1초다.

### 실무 메모

- 운영 환경에서는 `auto_explain` 확장으로 일정 시간 이상 걸린 쿼리의 계획을 로그에 남길 수 있다. 느린 쿼리를 사후에 분석할 때 유용하다.
- 계획을 공유할 때는 텍스트 그대로 붙이자. explain.depesz.com 같은 도구에 붙여 넣으면 노드별 자체 시간을 계산해 보여 준다.

### 확인 질문

1. `EXPLAIN`과 `EXPLAIN ANALYZE`의 숫자 중 추정치는 무엇이고 실측치는 무엇인가?
2. `Rows Removed by Filter: 999992`, 실제 rows 8이라는 결과에서 무엇을 의심해야 하는가?
3. 계획 트리에서 어떤 노드부터 실행되는가?
4. `WHERE date_trunc('day', ordered_at) = ...` 조건이 느린 이유 두 가지는 무엇인가?

> 실행 환경: PostgreSQL 16, 병렬 쿼리 끔. 시간은 환경에 따라 다르지만 계획의 모양과 행 수는 같다.
