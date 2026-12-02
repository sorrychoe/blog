# 08. 베스트 프랙티스 & 치트시트

## 8.1 분석가가 자주 하는 실수 Top 10

| #  | ❌ 실수                                                 | ✅ 정답                                            |
| -- | ------------------------------------------------------- | -------------------------------------------------- |
| 1  | SQL에 `CURRENT_DATE - 1`, 파이썬에 `datetime.now()` | `{{ ds }}`, `data_interval_start/end`          |
| 2  | `INSERT`만 해서 재실행 시 중복                        | delete-insert / MERGE / 파티션 overwrite           |
| 3  | `start_date=datetime.now()`                           | 고정 날짜 (`datetime(2026, 1, 1)`)               |
| 4  | DataFrame을 XCom으로 넘김                               | 저장소에 쓰고 경로만 넘김                          |
| 5  | 무거운 처리를 pandas로 워커에서                         | 집계는 DW(SQL)에 맡기고 Airflow는 지휘만           |
| 6  | DAG 파일 최상단에서 DB/API/Variable 조회                | 태스크 내부 또는 템플릿에서                        |
| 7  | 한 태스크에 모든 단계                                   | 재실행 단위로 분리                                 |
| 8  | 분기 후 합류 태스크 trigger_rule 기본값                 | `none_failed_min_one_success`                    |
| 9  | timeout 없는 poke 센서                                  | `timeout` + `mode="reschedule"`/deferrable     |
| 10 | UTC/KST 혼동                                            | `start_date`에 tz 지정, 템플릿 값은 UTC임을 기억 |

## 8.2 DAG 파일 최상단 코드는 "계속" 실행된다

```python
# ❌ DAG Processor가 파일을 파싱할 때마다(수십 초 간격) 실행됨
import pandas as pd
df = pd.read_sql("SELECT ...", engine)        # 파싱마다 쿼리!
tables = Variable.get("tables").split(",")    # 파싱마다 조회!

# ✅ 무거운 일은 태스크 안에서
@task
def extract():
    import pandas as pd                        # 무거운 import도 태스크 안으로
    ...
```

**규칙: DAG 파일 최상단에는 "구조 정의"만. 실제 일은 태스크 안에서.**

## 8.3 권장 프로젝트 구조

```
dags/
├── sales/
│   ├── daily_sales_report.py      # DAG 정의 (얇게)
│   └── sql/
│       └── daily_sales.sql        # SQL은 파일로 분리 → 리뷰·재사용 쉬움
├── marketing/
│   └── campaign_mart.py
└── common/
    └── alerts.py                  # 실패 알림 콜백 등 공용 함수
```

## 8.4 "좋은 분석 DAG" 템플릿 (오늘 배운 것 종합)

```python
from datetime import datetime, timedelta
from airflow.sdk import dag, task, Asset
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.providers.common.sql.sensors.sql import SqlSensor

from common.alerts import notify_failure

orders = Asset("postgres://dw/raw/orders")
sales_mart = Asset("postgres://dw/mart/daily_sales")


@dag(
    dag_id="daily_sales_report",
    schedule="0 1 * * *",                         # 매일 01:00 UTC (= 10:00 KST)
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["analytics", "sales"],
    default_args={
        "owner": "data-analytics",
        "retries": 2,
        "retry_delay": timedelta(minutes=10),
        "execution_timeout": timedelta(hours=1),
        "on_failure_callback": notify_failure,
    },
    template_searchpath=["/opt/airflow/dags/sales/sql"],
)
def daily_sales_report():

    wait_orders = SqlSensor(                       # 06장: 원천 도착 대기
        task_id="wait_orders",
        conn_id="dw_postgres",
        sql="SELECT COUNT(*) FROM raw.orders WHERE dt = '{{ ds }}'",
        poke_interval=600,
        timeout=60 * 60 * 3,
        mode="reschedule",
    )

    build_mart = SQLExecuteQueryOperator(          # 03장: 멱등한 delete-insert
        task_id="build_mart",
        conn_id="dw_postgres",
        sql="daily_sales.sql",
        outlets=[sales_mart],                      # 06장: 하류 DAG에 갱신 알림
    )

    @task
    def check_quality(ds=None) -> int:             # 04장: 작은 값만 XCom으로
        from airflow.providers.postgres.hooks.postgres import PostgresHook
        cnt = PostgresHook("dw_postgres").get_first(
            "SELECT COUNT(*) FROM mart.daily_sales WHERE sales_date = %s", parameters=[ds]
        )[0]
        if cnt == 0:
            raise ValueError(f"{ds} 마트 결과 0건")  # 실패 → 알림 → 하류 중단
        return cnt

    @task
    def send_report(row_count: int, ds=None):
        print(f"{ds} 리포트 발송 ({row_count} rows)")

    wait_orders >> build_mart >> send_report(check_quality())


daily_sales_report()
```

## 8.5 치트시트

### 날짜 템플릿 (`@daily`, 10/22 구간 Run 기준)

```
{{ ds }}                    2026-10-22
{{ ds_nodash }}             20261022
{{ data_interval_start }}   2026-10-22T00:00:00+00:00
{{ data_interval_end }}     2026-10-23T00:00:00+00:00
{{ macros.ds_add(ds, -7) }} 2026-10-15
{{ data_interval_start.in_timezone('Asia/Seoul') }}
```

### CLI

```bash
airflow dags list                                   # DAG 목록
airflow dags list-import-errors                     # 파싱 실패 원인
airflow dags test <dag_id> <date>                   # 로컬 1회 전체 실행
airflow tasks test <dag_id> <task_id> <date>        # 태스크 1개 실행 (이력 안 남김)
airflow dags trigger <dag_id> -c '{"region":"KR"}'  # 수동 실행 + 파라미터
airflow dags pause|unpause <dag_id>
airflow tasks clear <dag_id> -t <regex> -d -s <start> -e <end>   # 재실행
airflow backfill create --dag-id <id> --from-date <d> --to-date <d>
```

### 2.x → 3.x 읽기 변환표 (옛 코드 볼 때)

| 2.x                                                 | 3.x                                                                    |
| --------------------------------------------------- | ---------------------------------------------------------------------- |
| `from airflow.decorators import dag, task`        | `from airflow.sdk import dag, task`                                  |
| `from airflow.operators.bash import BashOperator` | `from airflow.providers.standard.operators.bash import BashOperator` |
| `schedule_interval=`                              | `schedule=`                                                          |
| `execution_date`                                  | `logical_date`                                                       |
| `Dataset`                                         | `Asset`                                                              |
| `SubDagOperator`                                  | `TaskGroup`                                                          |
| `sla=`                                            | 제거 (Deadline Alerts)                                                 |
| `catchup` 기본 `True`                           | 기본 `False`                                                         |
| `airflow webserver`                               | `airflow api-server`                                                 |

## 8.6 하루 복습 — 이 질문에 답할 수 있으면 졸업

1. DAG / DAG Run / Task / Task Instance 의 차이는?
2. 10/23 오전에 돈 `@daily` Run의 `ds`는 왜 10/22인가?
3. 재실행해도 안전한 적재 SQL은 어떻게 쓰나?
4. 태스크 간 큰 데이터는 어떻게 넘기나?
5. 분기 후 합류 태스크에 필요한 설정은?
6. 원천 적재 완료를 기다리는 두 가지 방법과 차이는?
7. 장애 시 Grid에서 어디를 보고, 고친 뒤 무엇을 Clear 하나?
8. DAG 파일 최상단에 두면 안 되는 코드는?

## 더 보기

- 공식 문서: https://airflow.apache.org/docs/apache-airflow/stable/
- Airflow 3 업그레이드 가이드: https://airflow.apache.org/docs/apache-airflow/stable/installation/upgrading_to_airflow3.html
- Provider 목록: https://airflow.apache.org/docs/#providers-packages-docs-apache-airflow-providers-index-html
