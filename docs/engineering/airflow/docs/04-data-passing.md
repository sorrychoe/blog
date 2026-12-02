# 04. 데이터 주고받기: XCom, 템플릿, Variable, Connection

## 4.1 태스크는 서로 메모리를 공유하지 않는다

각 태스크는 **별도 프로세스(때로는 별도 서버)** 에서 실행된다. 전역 변수, pandas DataFrame을 그대로 넘길 수 없다.

```
extract (워커 A)  ──?──▶  transform (워커 B)
```

넘기는 방법은 둘 중 하나:

1. **작은 값** → XCom
2. **큰 데이터** → 외부 저장소(S3, GCS, DW 테이블)에 쓰고, **경로/테이블명만** XCom으로

## 4.2 XCom (cross-communication)

TaskFlow에서는 `return` 하면 자동으로 XCom에 저장되고, 인자로 받으면 자동으로 꺼내진다.

```python
@task
def get_target_tables() -> list[str]:
    return ["orders", "customers"]          # → XCom 저장

@task
def count_rows(tables: list[str]):          # ← XCom 조회
    for t in tables:
        print(t)

count_rows(get_target_tables())
```

전통 방식에서는 `ti.xcom_pull`:

```python
def _report(ti):
    total = ti.xcom_pull(task_ids="transform")   # transform 태스크의 return 값
    print(total)
```

### ✅ / ❌ XCom 사용 기준

```python
# ❌ 수백 MB DataFrame을 return → 메타DB 폭발, 직렬화 에러
@task
def extract():
    return pd.read_sql("SELECT * FROM big_table", conn)

# ✅ 데이터는 저장소에, XCom에는 위치만
@task
def extract(ds=None) -> str:
    path = f"s3://analytics/tmp/orders/dt={ds}/orders.parquet"
    pd.read_sql(...).to_parquet(path)
    return path
```

> XCom은 "**메모지**"다. 택배 상자가 아니다. (JSON 직렬화 가능한 작은 값: 숫자, 문자열, 짧은 리스트/딕셔너리)

## 4.3 Jinja 템플릿

Operator의 일부 인자(`sql`, `bash_command` 등 *templated fields*)는 실행 직전에 Jinja로 렌더링된다.

```python
BashOperator(
    task_id="export",
    bash_command="python export.py --date {{ ds }} --env {{ var.value.env }}",
)
```

| 문법 | 의미 |
|---|---|
| `{{ ds }}`, `{{ data_interval_start }}` | 실행 구간 (03장) |
| `{{ var.value.my_key }}` | Variable 값 |
| `{{ conn.my_conn.host }}` | Connection 정보 |
| `{{ params.region }}` | DAG/트리거 파라미터 |
| `{{ ti.xcom_pull(task_ids='x') }}` | 다른 태스크의 XCom |

렌더링 결과는 UI의 Task Instance → **Rendered Template** 탭에서 확인할 수 있다. "쿼리에 날짜가 이상하게 들어갔다" 싶으면 가장 먼저 볼 곳.

> ⚠️ 템플릿은 **templated field 안에서만** 동작한다. 일반 파이썬 문자열에 `{{ ds }}`를 써봐야 그대로 문자열로 남는다. `@task` 안에서는 인자로 받자(03장).

## 4.4 Params — 수동 실행 시 입력값 받기

```python
from airflow.sdk import dag, task, Param

@dag(schedule=None, params={"region": Param("KR", enum=["KR", "JP", "US"])})
def adhoc_report():
    @task
    def run(params=None):
        print(params["region"])
    run()

adhoc_report()
```

UI에서 Trigger 시 폼이 나타나 값을 고를 수 있다. 분석가용 "버튼 하나로 돌리는 애드혹 리포트"에 유용.

## 4.5 Variable — 설정값 저장소

환경별로 바뀌는 값, 하드코딩하기 싫은 값을 UI(Admin → Variables)에서 관리.

```python
from airflow.sdk import Variable

@task
def notify():
    channel = Variable.get("report_slack_channel", default="#data-alerts")
    cfg = Variable.get("report_config", deserialize_json=True)
```

> ❌ DAG 파일 **최상단**에서 `Variable.get()` 호출 금지 — DAG 파일은 수시로 파싱되므로 매번 조회가 일어난다. **태스크 안**에서 또는 템플릿(`{{ var.value.x }}`)으로 쓰자.

## 4.6 Connection — 접속 정보 저장소

DB 호스트/계정/비밀번호를 코드에 쓰지 않고, `conn_id` 이름으로만 참조한다. (Admin → Connections, 또는 Secrets Backend)

```python
# Operator에서
SQLExecuteQueryOperator(task_id="q", conn_id="dw_postgres", sql="SELECT 1")

# 파이썬에서는 Hook으로
from airflow.providers.postgres.hooks.postgres import PostgresHook

@task
def fetch(ds=None):
    hook = PostgresHook(postgres_conn_id="dw_postgres")
    df = hook.get_pandas_df("SELECT * FROM mart.daily_sales WHERE sales_date = %s", parameters=[ds])
    return len(df)
```

| 개념 | 역할 |
|---|---|
| **Connection** | 접속 정보 (어디에, 누구로) |
| **Hook** | Connection을 이용해 실제 접속하는 파이썬 클라이언트 |
| **Operator** | Hook을 감싸 "태스크 하나"로 만든 것 |

> 🔐 비밀번호를 Variable이나 코드에 넣지 말 것. 반드시 Connection(또는 Secrets Backend).

## ✅ 체크포인트
- 1GB 데이터를 다음 태스크에 넘기려면?
- SQL에 날짜가 이상하게 들어갔을 때 UI 어디서 확인하나?
- Variable / Connection / Param 각각 언제 쓰나?
