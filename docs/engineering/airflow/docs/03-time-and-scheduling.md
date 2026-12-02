# 03. 시간의 개념 ★ 오늘 가장 중요한 장

분석가가 Airflow에서 겪는 혼란의 80%는 **"날짜"** 에서 나온다. 이 장만큼은 확실히 잡고 가자.

## 3.1 Data Interval: Airflow는 "구간이 끝난 뒤" 실행한다

`schedule="@daily"` DAG의 Run 하나는 **하루치 데이터 구간**을 담당한다.

```
          data_interval_start          data_interval_end
                 │                            │
  ───────────────●════════ 10/22 하루 ═════════●──────────▶
              10/22 00:00                  10/23 00:00
                                               ▲
                                        여기서 실행됨 (구간이 다 찬 뒤)
```

- 10/22 데이터를 처리하는 Run은 **10/23 00:00 이후에** 시작된다.
- 이 Run의 `logical_date` = `data_interval_start` = **10/22** (스케줄 Run 기준)
- 즉 **`logical_date`는 "실행된 시각"이 아니라 "처리 대상 구간의 시작"** 이다.

> 💡 "어제 데이터를 오늘 처리한다"는 배치 상식이 Airflow에는 기본으로 내장되어 있다. 그러니 SQL에서 `CURRENT_DATE - 1`을 쓰지 말고, Airflow가 넘겨주는 구간 값을 쓰자.

## 3.2 쿼리에서 날짜 쓰는 법 (Jinja 템플릿)

```sql
-- sql/daily_sales.sql
DELETE FROM mart.daily_sales WHERE sales_date = '{{ ds }}';

INSERT INTO mart.daily_sales
SELECT '{{ ds }}'::date AS sales_date, item, SUM(amount)
FROM raw.orders
WHERE ordered_at >= '{{ data_interval_start }}'
  AND ordered_at <  '{{ data_interval_end }}'
GROUP BY item;
```

| 템플릿 변수 | 10/22 구간 Run에서의 값 | 용도 |
|---|---|---|
| `{{ ds }}` | `2026-10-22` | 파티션 키, 날짜 컬럼 |
| `{{ ds_nodash }}` | `20261022` | 테이블/파일명 접미사 |
| `{{ data_interval_start }}` | `2026-10-22T00:00:00+00:00` | WHERE 하한 (포함) |
| `{{ data_interval_end }}` | `2026-10-23T00:00:00+00:00` | WHERE 상한 (미포함) |
| `{{ logical_date }}` | `2026-10-22T00:00:00+00:00` | 구간 기준 시각 |

`@task` 함수에서는 인자 이름으로 받는다:

```python
@task
def extract(data_interval_start=None, data_interval_end=None, ds=None):
    query = f"... WHERE ts >= '{data_interval_start}' AND ts < '{data_interval_end}'"
```

> ⚠️ 2.x: `execution_date`, `next_ds`, `prev_ds` 등은 3.x에서 **제거**됐다. 옛 코드에서 보이면 `logical_date` / `data_interval_*` 로 바꿔 읽으면 된다.
> ⚠️ 3.x: **수동 실행(Trigger)** 한 Run은 `logical_date`가 비어(None) 있을 수 있다. 날짜 기반 처리라면 data interval 값을 쓰거나 트리거 시 날짜를 지정하자.

## 3.3 타임존 — 기본은 UTC

Airflow 내부 시간은 **UTC**. 한국 기준 "매일 오전 9시"를 원한다면:

```python
import pendulum

@dag(
    schedule="0 9 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Seoul"),  # ← DAG 타임존 지정
    catchup=False,
)
def kst_morning_report(): ...
```

- `start_date`에 타임존을 주면 cron이 그 타임존 기준으로 해석된다.
- 단, 템플릿 변수(`ds`, `data_interval_start`)는 **UTC로 렌더링**된다 → 한국 날짜가 필요하면 변환하거나 `{{ data_interval_start.in_timezone('Asia/Seoul') }}` 사용. (이 부분이 실무 버그 1순위)

## 3.4 schedule 표현법

```python
schedule="@daily"            # 매일 00:00
schedule="@hourly"
schedule="0 6 * * 1-5"       # 평일 06:00 (cron)
schedule=timedelta(hours=4)  # 4시간 간격
schedule=None                # 수동/외부 트리거 전용
schedule=[Asset("s3://bucket/orders")]   # 데이터 도착 시 (06장)
```

## 3.5 catchup과 backfill — 과거 날짜 처리

```
start_date = 10/01, 오늘 = 10/23, schedule=@daily 인 DAG를 처음 켰다

catchup=True  → 10/01 ~ 10/22 구간 Run 22개가 줄줄이 생성됨  😱
catchup=False → 가장 최근 구간(10/22) 1개만 실행
```

과거를 **의도적으로** 다시 돌리고 싶을 때가 **backfill**:

```bash
# 3.x: 스케줄러가 관리하는 backfill (UI의 DAG 화면 "Trigger → Backfill"로도 가능)
airflow backfill create --dag-id daily_sales_report \
  --from-date 2026-09-01 --to-date 2026-09-30 \
  --max-active-runs 3
```

> 💡 대부분 팀은 `catchup=False`로 두고, 필요할 때만 backfill을 쓴다.

## 3.6 멱등성(Idempotency): 같은 날짜를 10번 돌려도 결과가 같아야 한다

Airflow 운영의 핵심은 "실패하면 **Clear 해서 다시 돌린다**"이다. 그러려면 재실행이 안전해야 한다.

```sql
-- ❌ 재실행할 때마다 데이터가 중복 적재됨
INSERT INTO mart.daily_sales SELECT ... WHERE sales_date = CURRENT_DATE - 1;

-- ✅ 해당 구간을 지우고 다시 넣음 (또는 MERGE / 파티션 overwrite)
DELETE FROM mart.daily_sales WHERE sales_date = '{{ ds }}';
INSERT INTO mart.daily_sales SELECT ... WHERE sales_date = '{{ ds }}';
```

멱등성 3원칙:

1. **"현재 시각" 대신 Airflow가 준 구간**을 쓴다 (`now()`, `CURRENT_DATE` ❌)
2. 적재는 **덮어쓰기**(delete-insert, MERGE, partition overwrite)
3. 결과 위치(테이블 파티션, 파일 경로)도 **날짜로 결정**한다 (`.../dt={{ ds }}/`)

## ✅ 체크포인트
- 10/23 09:00 에 실행된 `@daily` Run의 `ds`는? (→ `2026-10-22`)
- SQL에 `CURRENT_DATE - 1`이 있으면 backfill 시 무슨 일이 생기나?
- `catchup=True`인 DAG를 `start_date` 1년 전으로 켜면?
