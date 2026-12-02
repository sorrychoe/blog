# 06. 기다리기: Sensor와 Asset

"원천 데이터가 다 들어온 **다음에** 집계를 돌리고 싶다." — 시간 기반 스케줄만으로는 부족한 순간이 온다.

```
❌ 원천 적재가 보통 05:00에 끝나니까 06:00에 돌리자
   → 어느 날 원천이 07:00에 끝나면 빈 데이터로 리포트 발송
```

해결책은 두 가지: **Sensor(조건이 될 때까지 기다림)** 와 **Asset(데이터가 갱신되면 실행됨)**.

## 6.1 Sensor — 조건이 참이 될 때까지 대기하는 태스크

```python
from airflow.providers.standard.sensors.filesystem import FileSensor
from airflow.providers.common.sql.sensors.sql import SqlSensor

wait_file = FileSensor(
    task_id="wait_orders_file",
    filepath="/data/landing/orders_{{ ds_nodash }}.csv",
    poke_interval=300,          # 5분마다 확인
    timeout=60 * 60 * 3,        # 3시간 지나면 실패
    mode="reschedule",          # 기다리는 동안 워커 슬롯 반납
)

wait_partition = SqlSensor(
    task_id="wait_orders_loaded",
    conn_id="dw_postgres",
    sql="SELECT COUNT(*) FROM raw.orders WHERE dt = '{{ ds }}'",   # 0이 아니면 통과
    poke_interval=600,
    timeout=60 * 60 * 4,
    mode="reschedule",
)

wait_partition >> aggregate
```

파이썬 조건이면 `@task.sensor`:

```python
from airflow.sdk import task, PokeReturnValue

@task.sensor(poke_interval=300, timeout=3600, mode="reschedule")
def wait_api_ready() -> PokeReturnValue:
    ok = check_upstream_status()
    return PokeReturnValue(is_done=ok)
```

### Sensor 모드 — 꼭 알아야 할 것

| 모드 | 동작 | 언제 |
|---|---|---|
| `poke` (기본) | 워커 슬롯을 **붙잡고** 계속 확인 | 몇 분 이내 짧은 대기 |
| `reschedule` | 확인 사이에 슬롯을 **반납** (UI에 `up_for_reschedule`) | 수십 분~수 시간 대기 |
| `deferrable=True` | 트리거러(Triggerer)에 위임, 비동기로 대기 (UI에 보라색 `deferred`) | 지원되는 센서라면 가장 효율적 |

> ❌ `timeout` 없는 poke 센서 수십 개 = 워커 슬롯 전부 점유 → **다른 DAG까지 멈춤**. 센서에는 항상 `timeout`과 `reschedule`/`deferrable`을.

## 6.2 Asset — 데이터 인지(data-aware) 스케줄링

Sensor가 "**기다리는**" 방식이라면 Asset은 "**알림을 받는**" 방식이다.

```python
from airflow.sdk import Asset, dag, task

orders_asset = Asset("postgres://dw/raw/orders")     # 데이터의 이름표 (URI 문자열)

# ── 생산자 DAG (데이터 엔지니어링 팀) ──
@dag(schedule="@daily", start_date=datetime(2026, 1, 1), catchup=False)
def ingest_orders():
    @task(outlets=[orders_asset])                  # 성공하면 "orders 갱신됨" 이벤트 발생
    def load_orders(): ...
    load_orders()

# ── 소비자 DAG (분석 팀) ──
@dag(schedule=[orders_asset], start_date=datetime(2026, 1, 1), catchup=False)
def sales_mart():                                  # orders가 갱신될 때마다 실행
    @task
    def build_mart(): ...
    build_mart()

ingest_orders()
sales_mart()
```

```
 ingest_orders ──(load_orders 성공)──▶ [Asset: raw/orders 갱신 이벤트] ──▶ sales_mart 실행
```

여러 Asset 조합도 가능:

```python
schedule=(orders_asset & users_asset)       # 둘 다 갱신되면
schedule=(orders_asset | refunds_asset)     # 둘 중 하나라도 갱신되면
```

Asset의 장점:

- DAG 간 **결합이 느슨**해진다 (생산자 DAG 이름을 몰라도 됨)
- UI의 **Assets 화면**에서 데이터 계보(누가 만들고 누가 쓰는지)를 볼 수 있다
- 대기 태스크가 없어 워커 자원 낭비가 없다

주의할 점:

- Asset은 Airflow가 데이터를 **실제로 확인하지 않는다**. "그 태스크가 성공했다"는 사실만 전달한다.
- **같은 Airflow 안**의 태스크 성공으로만 이벤트가 생긴다 (외부 시스템 적재는 API로 이벤트를 보내거나 Sensor 사용).
- Asset으로 트리거된 Run은 시간 구간 개념이 약하다 → 날짜가 필요하면 이벤트의 메타데이터나 시간 기반 스케줄을 함께 고려.

> ⚠️ 2.x: 이 기능의 이름이 **Dataset**(`from airflow.datasets import Dataset`)이었다. 3.x에서 **Asset**으로 이름이 바뀌었다.

## 6.3 무엇을 쓸까?

| 상황 | 추천 |
|---|---|
| 같은 Airflow 안의 다른 DAG 결과를 기다림 | **Asset** |
| 외부 시스템이 파일/테이블을 떨어뜨림 | **Sensor** (`reschedule` 또는 deferrable) |
| 정해진 시각에 돌면 되고, 원천이 늘 제때 옴 | 그냥 **시간 스케줄** |
| 상류 DAG가 하류를 명시적으로 실행해야 함 | `TriggerDagRunOperator` |

## ✅ 체크포인트
- 3시간 기다리는 센서를 `poke` 모드로 두면 생기는 문제는?
- Asset 이벤트는 "데이터가 정말 들어왔는지" 보장하는가?
- 외부 팀이 S3에 파일을 떨어뜨리는 경우 Asset과 Sensor 중 무엇이 자연스러운가?
