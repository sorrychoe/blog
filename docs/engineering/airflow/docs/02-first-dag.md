# 02. 첫 DAG 해부하기

## 2.1 DAG 파일 = 그냥 파이썬 파일

`dags/` 폴더에 `.py` 파일을 두면 Airflow가 읽어서 DAG로 등록한다. 작성 방식은 두 가지.

### 방식 A: TaskFlow API (권장, 파이썬 위주라면 이것)

```python
# dags/daily_sales_report.py
from datetime import datetime
from airflow.sdk import dag, task


@dag(
    dag_id="daily_sales_report",          # UI에 표시되는 고유 이름 (생략 시 함수명)
    schedule="@daily",                    # 언제? (03장)
    start_date=datetime(2026, 1, 1),      # 언제부터 유효한가?
    catchup=False,                        # 과거 밀린 날짜를 몰아서 돌릴까? (03장)
    tags=["analytics", "sales"],
    default_args={"owner": "data-analytics", "retries": 2},
)
def daily_sales_report():

    @task
    def extract() -> list[dict]:
        return [{"item": "A", "amount": 100}, {"item": "B", "amount": 250}]

    @task
    def transform(rows: list[dict]) -> int:
        return sum(r["amount"] for r in rows)

    @task
    def load(total: int):
        print(f"오늘 매출 합계: {total}")

    load(transform(extract()))            # 함수 호출 관계 = 의존성 + 데이터 전달


daily_sales_report()                      # ← 이 호출이 있어야 DAG가 등록된다!
```

### 방식 B: 전통적인 Operator 방식 (기존 DAG에서 자주 보게 됨)

```python
from datetime import datetime
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator


def _transform():
    print("transforming...")


with DAG(
    dag_id="daily_sales_report_classic",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
):
    extract = BashOperator(task_id="extract", bash_command="echo extract")
    transform = PythonOperator(task_id="transform", python_callable=_transform)
    load = BashOperator(task_id="load", bash_command="echo load")

    extract >> transform >> load          # 의존성: 비트시프트 연산자
```

> 두 방식은 **섞어 쓸 수 있다**. 실무에서는 "SQL/외부 시스템 실행은 Operator, 파이썬 로직은 @task"가 흔한 조합.

> ⚠️ 2.x: import 경로가 `airflow.decorators`, `airflow.operators.bash` 였다. 3.x는 `airflow.sdk` 와 `airflow.providers.standard.*` 로 정리됐다. 회사 코드의 import를 보면 버전을 짐작할 수 있다.

## 2.2 DAG 인자 핵심 정리

| 인자 | 의미 | 분석가 팁 |
|---|---|---|
| `dag_id` | 고유 ID | 바꾸면 **이력이 끊기고 새 DAG**가 된다 |
| `schedule` | 실행 주기 | `"@daily"`, `"0 9 * * 1-5"`, `None`(수동), Asset 리스트 |
| `start_date` | 스케줄 시작 기준일 | **고정 날짜**로. `datetime.now()` 금지 |
| `catchup` | 과거 누락분 자동 실행 | 3.x 기본값 `False` (2.x는 `True`였음) |
| `default_args` | 모든 태스크에 공통 적용될 인자 | `retries`, `retry_delay`, `owner`, 알림 콜백 |
| `max_active_runs` | 동시에 돌 수 있는 Run 수 | 백필 시 DB 부하 조절용 |
| `tags` | UI 필터용 라벨 | 팀/도메인 기준으로 |

## 2.3 Operator는 "무엇을 실행하는가"의 종류

| 하고 싶은 일 | Operator / 데코레이터 |
|---|---|
| 파이썬 함수 실행 | `@task` / `PythonOperator` |
| 셸 명령 | `@task.bash` / `BashOperator` |
| SQL 실행 (Postgres, Snowflake 등) | `SQLExecuteQueryOperator` |
| BigQuery 잡 | `BigQueryInsertJobOperator` |
| 다른 DAG 실행 | `TriggerDagRunOperator` |
| 아무 일도 안 함 (자리표시/합류점) | `EmptyOperator` |
| 무언가를 기다림 | `*Sensor` (06장) |

Operator는 **Provider 패키지**로 설치된다: `apache-airflow-providers-postgres`, `...-google`, `...-snowflake`, `...-slack` 등.

```python
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator

agg = SQLExecuteQueryOperator(
    task_id="aggregate_daily_sales",
    conn_id="dw_postgres",              # 04장 Connection
    sql="sql/daily_sales.sql",          # 파일로 분리 가능 (Jinja 템플릿 적용됨)
)
```

## 2.4 태스크 단위는 어떻게 나누나?

- ✅ **재실행하고 싶은 단위**로 자른다. ("적재만 다시 돌리고 싶다" → 적재는 별도 태스크)
- ✅ 각 태스크는 **독립적으로 다시 돌려도 안전**해야 한다 (03장 멱등성)
- ❌ 한 태스크에 추출~발송을 다 넣기 → 실패 시 처음부터 다시
- ❌ 너무 잘게 쪼개기 (컬럼 하나당 태스크) → 스케줄링 오버헤드만 커짐

## 2.5 DAG 파일 로컬 검증

```bash
python dags/daily_sales_report.py           # 문법/임포트 에러 확인
airflow dags list-import-errors             # Airflow가 인식 못 한 DAG 원인
airflow dags test daily_sales_report 2026-10-01   # 스케줄러 없이 한 번 통째로 실행
airflow tasks test daily_sales_report transform 2026-10-01   # 태스크 하나만
```

## ✅ 체크포인트
- 파일 마지막의 `daily_sales_report()` 호출을 빼면 어떻게 되나?
- `dag_id`를 바꾸면 기존 실행 이력은?
- "SQL은 Operator, 파이썬 로직은 @task" 조합으로 DAG를 머릿속에 그려볼 수 있는가?
