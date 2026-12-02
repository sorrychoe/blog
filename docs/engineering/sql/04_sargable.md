# 04. 인덱스를 못 타는 쿼리

## Part 1. 방법론 배경

### 개요

- 인덱스를 만들었는데 실행 계획에 계속 `Seq Scan`이 나오는 경우가 있다. 대부분은 인덱스가 아니라 **쿼리를 쓰는 방식**이 문제다.
- 인덱스는 컬럼의 **원래 값**으로 정렬되어 있다. 조건에서 컬럼을 가공하면, 정렬된 값을 쓸 수 없어 전체를 읽게 된다. 인덱스를 쓸 수 있는 조건을 sargable(Search ARGument ABLE)하다고 한다.

### 활용 분야

- "인덱스가 있는데 왜 느린가" 진단, 코드 리뷰에서 SQL 점검, ORM이 만든 쿼리 확인.

## Part 2. 핵심 개념

### 인덱스를 못 쓰게 만드는 대표 패턴

| 패턴 | 예 | 고치는 방법 |
|---|---|---|
| 컬럼에 연산 | `customer_id + 0 = 4242` | 연산을 상수 쪽으로 옮긴다 |
| 컬럼에 함수 | `date_trunc('day', ordered_at) = ...` | 범위 조건으로 바꾸거나 함수 인덱스 |
| 컬럼 형변환 | `customer_id::text = '4242'` | 상수를 컬럼 타입에 맞춘다 |
| 타입이 다른 상수 | `customer_id = 4242.0` | 상수 타입을 맞춘다 |
| 앞쪽 와일드카드 | `email LIKE '%@gmail.com'` | `pg_trgm` 인덱스 |
| 서로 다른 컬럼의 OR | `a = 1 OR b > 100` | 양쪽에 인덱스(BitmapOr) 또는 `UNION` |

### 형변환의 방향

PostgreSQL은 타입이 다른 값을 비교할 때 더 넓은 타입으로 맞춘다. `int` 컬럼과 `numeric` 상수를 비교하면 **컬럼 쪽이** `numeric`으로 바뀐다. 컬럼이 가공되었으니 인덱스를 쓸 수 없다.

### 함수 인덱스와 IMMUTABLE

함수 결과로 인덱스를 만들 수 있다. 단, 같은 입력에 항상 같은 결과를 주는(IMMUTABLE) 함수만 가능하다. `timestamptz`를 `date`로 바꾸는 것은 세션의 시간대에 따라 결과가 달라지므로 IMMUTABLE이 아니다.

## Part 3. 예제

### 코드에 앞서

- `orders(customer_id)`와 `orders(ordered_at)`에 인덱스가 있다고 가정한다.
- 이메일 예제를 위해 고객 테이블에 이메일 컬럼을 추가한다.

```sql
CREATE INDEX orders_customer_id_idx ON orders (customer_id);
CREATE INDEX orders_ordered_at_idx ON orders (ordered_at);

ALTER TABLE customers ADD COLUMN email text;
UPDATE customers SET email = 'user' || customer_id || '@example.com';
CREATE INDEX customers_email_idx ON customers (email);
VACUUM ANALYZE;
```

### 1) 컬럼에 연산·형변환

같은 조건을 세 가지로 써 본다. 인덱스를 쓰면 0.1ms 안에 끝나는 쿼리다(01장).

```sql
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE customer_id + 0 = 4242;
--  Seq Scan on orders ... rows=8          Execution Time: 56.641 ms
--    Filter: ((customer_id + 0) = 4242)

EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE customer_id = 4242.0;
--  Seq Scan on orders ... rows=8          Execution Time: 101.841 ms
--    Filter: ((customer_id)::numeric = 4242.0)

EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM orders WHERE customer_id::text = '4242';
--  Seq Scan on orders ... rows=8          Execution Time: 102.768 ms
--    Filter: ((customer_id)::text = '4242'::text)
```

- 세 쿼리 모두 100만 행을 다 읽었다.
- 두 번째가 가장 눈에 띄지 않는 함정이다. 쿼리에는 형변환이 없는데, `Filter`를 보면 PostgreSQL이 `customer_id`를 `numeric`으로 바꿨다. 애플리케이션이 숫자를 실수형으로 넘기거나 ORM이 타입을 잘못 매핑하면 이런 일이 생긴다.
- 해결은 간단하다. 컬럼은 그대로 두고 상수를 컬럼 타입에 맞춘다(`customer_id = 4242`).

### 2) 날짜 조건

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT count(*) FROM orders WHERE ordered_at::date = '2025-01-15';
```

```
 Aggregate (actual time=153.195..153.196 rows=1 loops=1)
   ->  Seq Scan on orders (actual time=0.085..153.004 rows=1429 loops=1)
         Filter: ((ordered_at)::date = '2025-01-15'::date)
         Rows Removed by Filter: 998571
 Execution Time: 153.222 ms
```

**방법 1. 범위 조건으로 바꾸기** (가장 좋은 방법)

```sql
SELECT count(*) FROM orders
WHERE ordered_at >= '2025-01-15' AND ordered_at < '2025-01-16';
-- Index Only Scan, 0.34 ms (01장)
```

**방법 2. 함수 인덱스**

```sql
CREATE INDEX ON orders ((ordered_at::date));
-- ERROR:  functions in index expression must be marked IMMUTABLE
```

`timestamptz → date` 변환은 세션 시간대에 따라 결과가 달라서 인덱스로 만들 수 없다. 시간대를 명시하면 된다.

```sql
CREATE INDEX orders_kst_date_idx ON orders (((ordered_at AT TIME ZONE 'Asia/Seoul')::date));

EXPLAIN (ANALYZE, COSTS OFF)
SELECT count(*) FROM orders
WHERE (ordered_at AT TIME ZONE 'Asia/Seoul')::date = '2025-01-15';
```

```
 Aggregate (actual time=4.406..4.407 rows=1 loops=1)
   ->  Bitmap Heap Scan on orders (actual time=0.749..4.310 rows=1429 loops=1)
         ->  Bitmap Index Scan on orders_kst_date_idx (actual time=0.445..0.446 rows=1429 loops=1)
               Index Cond: (((ordered_at AT TIME ZONE 'Asia/Seoul'::text))::date = '2025-01-15'::date)
 Execution Time: 4.447 ms
```

- 153ms → 4.4ms. 단, 쿼리가 인덱스를 만든 식과 **정확히 같은 모양**이어야 쓰인다. 범위 조건이 가능하다면 인덱스를 하나 더 만드는 것보다 쿼리를 고치는 편이 낫다.

### 3) 서로 다른 컬럼의 OR

```sql
EXPLAIN (ANALYZE, COSTS OFF)
SELECT * FROM orders WHERE customer_id = 4242 OR amount > 199990;
```

```
 Seq Scan on orders (actual time=0.484..103.388 rows=42 loops=1)
   Filter: ((customer_id = 4242) OR (amount > '199990'::numeric))
   Rows Removed by Filter: 999958
 Execution Time: 103.409 ms
```

- `customer_id`에는 인덱스가 있지만 `amount`에는 없다. OR의 한쪽이라도 인덱스로 찾을 수 없으면 전체를 읽어야 한다.

```sql
CREATE INDEX orders_amount_idx ON orders (amount);
-- 같은 쿼리
```

```
 Bitmap Heap Scan on orders (actual time=0.052..0.156 rows=42 loops=1)
   ->  BitmapOr (actual time=0.035..0.035 rows=0 loops=1)
         ->  Bitmap Index Scan on orders_customer_id_idx (actual time=0.030..0.030 rows=8 loops=1)
         ->  Bitmap Index Scan on orders_amount_idx (actual time=0.004..0.004 rows=34 loops=1)
 Execution Time: 0.173 ms
```

- 양쪽 인덱스로 위치를 각각 모은 뒤 합집합(BitmapOr)을 만든다. 103ms → 0.17ms.

### 4) LIKE 검색

```sql
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM customers WHERE email LIKE 'user4242%';
```

```
 Seq Scan on customers (actual time=1.809..9.027 rows=11 loops=1)
   Filter: (email ~~ 'user4242%'::text)
```

- 앞쪽이 고정된 `LIKE`인데도 인덱스를 쓰지 않았다. 이 DB의 정렬 규칙(collation)이 `C.UTF-8`이기 때문이다. PostgreSQL은 정렬 규칙이 정확히 `C`일 때만 일반 B-tree 인덱스를 `LIKE` 앞쪽 일치에 쓴다. 한국어 서비스에서 흔히 쓰는 `ko_KR.UTF-8`도 마찬가지다.

```sql
CREATE INDEX customers_email_pattern_idx ON customers (email text_pattern_ops);
```

```
 Index Scan using customers_email_pattern_idx on customers (actual time=0.041..0.045 rows=11 loops=1)
   Index Cond: ((email ~>=~ 'user4242'::text) AND (email ~<~ 'user4243'::text))
 Execution Time: 0.064 ms
```

- `text_pattern_ops`는 문자를 바이트 순서로 비교하는 인덱스라 앞쪽 일치를 범위 조건으로 바꿔 처리한다.

**앞쪽 와일드카드** `LIKE '%...'`는 B-tree로는 어떻게 해도 안 된다. `pg_trgm` 확장의 GIN 인덱스를 쓴다.

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX customers_email_trgm_idx ON customers USING gin (email gin_trgm_ops);

EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM customers WHERE email LIKE '%4242@example.com';
```

```
 Bitmap Heap Scan on customers (actual time=4.829..4.843 rows=10 loops=1)
   ->  Bitmap Index Scan on customers_email_trgm_idx (actual time=4.819..4.819 rows=10 loops=1)
         Index Cond: (email ~~ '%4242@example.com'::text)
 Execution Time: 4.864 ms
```

- 문자열을 세 글자씩(trigram) 쪼개 색인해 두고, 패턴에 들어 있는 세 글자 조각을 모두 가진 행만 찾는다.
- 여기서는 9.6ms → 4.9ms로 이득이 크지 않다. `example.com` 같은 흔한 조각은 거의 모든 행에 있어서 걸러내는 힘이 약하기 때문이다. 검색어가 특이할수록 효과가 크다.

### 5) 대소문자 무시 검색

```sql
EXPLAIN (ANALYZE, COSTS OFF) SELECT * FROM customers WHERE lower(email) = 'user4242@example.com';
-- Seq Scan, 28.861 ms

CREATE INDEX customers_email_lower_idx ON customers (lower(email));
-- Index Scan using customers_email_lower_idx, 0.046 ms
```

- 함수 인덱스는 이렇게 "항상 같은 함수로 비교하는" 조회에 잘 맞는다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **컬럼 쪽에 함수를 씌운다.** `WHERE year(created_at) = 2025`, `WHERE substr(code, 1, 3) = 'ABC'` 같은 조건은 범위나 앞쪽 일치로 바꾸자.
- **파라미터 타입을 확인하지 않는다.** 애플리케이션이 `bigint` 컬럼에 문자열을, `int` 컬럼에 실수를 넘기면 조용히 Seq Scan이 된다. 실행 계획의 `Filter`에 `::numeric`, `::text`가 보이면 의심하자.
- **`LIKE '%키워드%'` 검색을 B-tree로 해결하려 한다.** 검색 기능이 중요하다면 `pg_trgm`이나 전문 검색(`tsvector`)을 쓴다.
- **정렬 규칙을 모른 채 `LIKE` 인덱스를 만든다.** `C`가 아닌 DB에서는 `text_pattern_ops`가 필요하다.

### 실무 메모

- 실행 계획에서 `Index Cond`에 있는 조건은 인덱스로 처리된 것이고, `Filter`에 있는 조건은 읽은 뒤에 거른 것이다. **조건이 어디에 나오는지**를 보면 인덱스를 제대로 쓰는지 바로 알 수 있다.
- 함수 인덱스는 쿼리와 식이 정확히 같아야 하므로, 여러 곳에서 같은 식을 쓴다면 뷰나 생성 컬럼(generated column)으로 한 번만 정의해 두자.

### 확인 질문

1. `WHERE customer_id = 4242.0`이 인덱스를 쓰지 못하는 이유는 무엇인가?
2. `ordered_at::date`로 함수 인덱스를 만들 수 없는 이유는 무엇이고, 어떻게 해결하는가?
3. 실행 계획에서 같은 조건이 `Index Cond`에 있을 때와 `Filter`에 있을 때는 어떻게 다른가?
4. `LIKE '%키워드'` 검색에 B-tree 인덱스가 쓸모없는 이유는 무엇인가?
