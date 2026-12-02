# 09. 쓰기와 운영

## Part 1. 방법론 배경

### 개요

- 지금까지는 읽기를 다뤘다. 하지만 데이터 파이프라인과 배치 작업에서는 **쓰기**가 병목이 되는 경우가 많다. 같은 데이터를 넣어도 방법에 따라 속도가 수백 배 차이 난다.
- PostgreSQL은 `UPDATE`와 `DELETE`를 할 때 기존 행을 지우지 않고 새 버전을 만든다(MVCC). 그래서 쓰기가 많은 테이블은 **죽은 행**이 쌓여 커지고, 이를 정리하는 것이 `VACUUM`이다.

### 활용 분야

- 대량 적재 파이프라인, 배치 `UPDATE`, 테이블이 점점 커지고 느려질 때, 운영 중인 테이블의 유지보수.

## Part 2. 핵심 개념

### 쓰기 비용은 어디서 오나

| 비용 | 설명 | 줄이는 법 |
|---|---|---|
| 커밋 | 커밋할 때마다 WAL을 디스크에 기록(fsync)한다 | 여러 행을 한 트랜잭션으로 묶는다 |
| 왕복 | 문장마다 클라이언트와 서버가 주고받는다 | 여러 행을 한 문장으로(`VALUES (...), (...)`) |
| 파싱·계획 | 문장마다 해석하고 계획을 세운다 | `COPY`, prepared statement |
| 인덱스 | 행마다 모든 인덱스를 갱신한다 | 대량 적재 전 인덱스 제거 후 재생성(03장) |

### MVCC와 죽은 행

- `UPDATE`는 "옛 행을 죽은 것으로 표시 + 새 행 추가"다. 옛 행은 그 행을 보고 있던 트랜잭션이 끝날 때까지 남아 있어야 한다.
- 죽은 행도 테이블과 인덱스의 공간을 차지하고, Seq Scan은 죽은 행까지 읽는다.

### VACUUM과 VACUUM FULL

| 명령 | 하는 일 | 잠금 |
|---|---|---|
| `VACUUM` | 죽은 행의 공간을 **재사용 가능**으로 표시, visibility map 갱신 | 읽기·쓰기를 막지 않는다 |
| `VACUUM FULL` | 테이블을 새로 써서 크기를 **줄인다** | 테이블 전체를 막는다 |

- `VACUUM`은 파일 크기를 줄이지 않는다. 대신 이후의 쓰기가 그 빈 공간을 다시 쓴다.
- autovacuum이 보통 자동으로 처리하지만, 쓰기가 몰리는 테이블에서는 따라가지 못할 수 있다.

## Part 3. 예제

### 1) 2만 행을 넣는 네 가지 방법

`(id, customer_id, amount)` 테이블에 2만 행을 넣는다. 같은 데이터로 네 방법을 비교했다.

```sql
-- ① 문장마다 커밋 (autocommit)
INSERT INTO load_t VALUES (1, 7920, 37.50);
INSERT INTO load_t VALUES (2, 15839, 74.50);
-- ... 2만 문장

-- ② 한 트랜잭션으로 묶기
BEGIN;
INSERT INTO load_t VALUES (1, 7920, 37.50);
-- ... 2만 문장
COMMIT;

-- ③ 여러 행을 한 문장에 (1,000행씩)
INSERT INTO load_t VALUES (1, 7920, 37.50), (2, 15839, 74.50), ... ;

-- ④ COPY
\copy load_t FROM 'load.csv' CSV
```

| 방법 | 시간 | 이전 대비 |
|---|---|---|
| ① 문장마다 커밋 | 20,521 ms | — |
| ② 한 트랜잭션 | 3,173 ms | 6.5배 빠름 |
| ③ 다중 행 `INSERT` | 108 ms | 29배 빠름 |
| ④ `COPY` | 23 ms | 4.7배 빠름 |

- ①→②: 커밋을 2만 번에서 1번으로 줄였다. 커밋마다 디스크에 기록을 확정하는 비용이 사라졌다.
- ②→③: 문장을 2만 개에서 20개로 줄였다. 왕복과 파싱 비용이 사라졌다.
- ④ `COPY`는 대량 적재 전용 경로라 가장 빠르다. ①과 비교하면 약 900배다.
- ORM으로 한 행씩 `save()`하는 코드가 ①이다. 대량 데이터라면 일괄 삽입 기능이나 `COPY`를 쓰자.

### 2) UPDATE가 테이블을 부풀린다

주문 테이블 사본을 만들고, autovacuum을 끈 채 절반의 행을 수정한다.

```sql
CREATE TABLE orders_copy WITH (autovacuum_enabled = false) AS SELECT * FROM orders;
CREATE INDEX ON orders_copy (customer_id);
-- 테이블 65 MB, 인덱스 9 MB

UPDATE orders_copy SET status = 'paid' WHERE order_id <= 500000;
-- 테이블 97 MB, 인덱스 18 MB

SELECT n_live_tup, n_dead_tup FROM pg_stat_user_tables WHERE relname = 'orders_copy';
--  n_live_tup | n_dead_tup
--     1000000 |     500000
```

- 값을 거의 그대로 덮어썼는데도(대부분 이미 `paid`) 테이블이 65MB에서 97MB로, 인덱스는 두 배로 커졌다. 50만 행의 새 버전이 추가되고 옛 버전 50만 개가 죽은 행으로 남았다.
- 이 상태의 Seq Scan은 살아 있는 100만 행을 위해 150만 행 분량의 페이지를 읽는다.

### 3) VACUUM과 VACUUM FULL

```sql
VACUUM orders_copy;
-- n_dead_tup: 0, 테이블 크기: 97 MB (그대로)

UPDATE orders_copy SET status = 'paid' WHERE order_id <= 500000;   -- 한 번 더
-- 테이블 크기: 97 MB (더 커지지 않음)

VACUUM FULL orders_copy;
-- 테이블 65 MB, 인덱스 9 MB
```

- `VACUUM` 후에도 크기는 97MB 그대로다. 하지만 두 번째 `UPDATE`는 그 빈 공간을 재사용해서 테이블이 더 커지지 않았다.
- `VACUUM FULL`은 테이블을 새로 써서 원래 크기로 돌려놓았다. 대신 실행하는 동안 그 테이블의 **읽기와 쓰기가 모두 막힌다.** 운영 중인 큰 테이블에는 `pg_repack` 같은 도구를 검토한다.

### 4) 큰 UPDATE는 나눠서

수천만 행을 한 문장으로 수정하면 하나의 긴 트랜잭션이 된다. 그동안 다른 작업이 기다리고, 죽은 행이 한꺼번에 쌓이고, 실패하면 처음부터 다시 해야 한다. 기본키 범위로 나눠서 처리하자.

```sql
-- 1만 행씩 나눠서 처리 (배치마다 커밋)
UPDATE orders SET status = 'archived'
WHERE order_id > :last_id AND order_id <= :last_id + 10000
  AND ordered_at < '2024-06-01';
-- 애플리케이션이나 스크립트에서 :last_id를 늘려 가며 반복
```

- 배치 사이사이에 autovacuum이 죽은 행을 정리할 틈이 생긴다.
- 잠금이 짧게 유지되어 다른 쿼리가 오래 기다리지 않는다.

## Part 4. 이론과 실무

### 자주 하는 실수

- **대량 데이터를 한 행씩 커밋한다.** 가장 흔하고 비용이 큰 실수다. 최소한 트랜잭션으로 묶자.
- **"VACUUM을 했는데 용량이 안 줄었다"고 걱정한다.** 정상이다. 공간은 재사용 대상이 되었을 뿐 파일은 줄지 않는다.
- **운영 시간에 `VACUUM FULL`을 돌린다.** 테이블이 통째로 잠긴다.
- **긴 트랜잭션을 열어 둔다.** 오래 열린 트랜잭션(유휴 상태의 `BEGIN` 포함)이 있으면 그 이후의 죽은 행을 `VACUUM`이 지우지 못한다. `pg_stat_activity`에서 `state = 'idle in transaction'`인 세션을 주의하자.
- **대량 적재 후 통계를 갱신하지 않는다.** 적재 직후의 쿼리가 옛 통계로 계획을 세운다(08장).

### 실무 메모

- 대량 적재 순서: (인덱스 제거) → `COPY` → (인덱스 생성) → `ANALYZE`.
- 테이블별 죽은 행 비율은 `pg_stat_user_tables`의 `n_dead_tup / n_live_tup`으로 본다. 계속 높다면 그 테이블의 autovacuum 기준(`autovacuum_vacuum_scale_factor`)을 낮춘다.
- 자주 수정되는 컬럼에 인덱스가 없다면, PostgreSQL은 같은 페이지 안에서 새 버전을 만드는 HOT 업데이트로 인덱스 갱신을 건너뛸 수 있다. 자주 바뀌는 컬럼에 불필요한 인덱스를 걸지 않는 것도 쓰기 최적화다.

### 확인 질문

1. 한 행씩 커밋하는 적재가 느린 가장 큰 이유는 무엇인가?
2. 값을 거의 바꾸지 않는 `UPDATE`도 테이블을 키우는 이유는 무엇인가?
3. `VACUUM`과 `VACUUM FULL`의 차이는 무엇이고, 각각 언제 쓰는가?
4. 오래 열린 트랜잭션이 테이블 부풀림을 악화시키는 이유는 무엇인가?
