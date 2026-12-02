# 05. 흐름 제어: 의존성, 분기, Trigger Rule, TaskGroup, 동적 매핑

## 5.1 의존성 표현

```python
a >> b >> c                 # a 다음 b 다음 c
a >> [b, c] >> d            # a 후 b, c 병렬 → 둘 다 끝나면 d
[b, c] << a                 # 반대 방향도 가능 (가독성상 >> 권장)

from airflow.sdk import chain
chain(a, [b, c], [d, e], f) # b→d, c→e 짝지어 연결
```

TaskFlow에서는 **함수 호출 관계가 곧 의존성**이고, 데이터 전달이 없는 순서만 필요하면 `>>` 를 섞는다.

```python
raw = extract()
cleaned = transform(raw)
cleaned >> notify_start()    # 데이터 없이 순서만
```

```
          ┌─▶ b ─┐
   a ─────┤      ├──▶ d
          └─▶ c ─┘
```

## 5.2 Trigger Rule — "언제 내가 실행되나"

기본값은 `all_success`: **상류가 전부 성공해야** 실행. 상황에 따라 바꾼다.

| trigger_rule | 실행 조건 | 대표 용도 |
|---|---|---|
| `all_success` (기본) | 상류 전부 성공 | 일반 파이프라인 |
| `all_done` | 성공/실패 상관없이 상류가 다 끝나면 | 임시 테이블 정리(cleanup) |
| `one_failed` | 상류 중 하나라도 실패 | 실패 알림 태스크 |
| `none_failed` | 실패 없음 (skip은 허용) | **분기 후 합류 지점** |
| `none_failed_min_one_success` | 실패 없고 1개 이상 성공 | 분기 후 합류 (더 엄격) |

```python
@task(trigger_rule="all_done")
def cleanup_tmp_tables():
    ...
```

## 5.3 분기 (Branching)

조건에 따라 경로를 고르고, 선택되지 않은 경로는 **skipped** 처리된다.

```python
from airflow.sdk import task
from airflow.providers.standard.operators.empty import EmptyOperator

@task.branch
def is_month_end(data_interval_end=None) -> str:
    # 구간이 끝나는 날이 1일이면 = 방금 월말 하루치를 처리 중
    return "monthly_report" if data_interval_end.day == 1 else "skip_monthly"

monthly = EmptyOperator(task_id="monthly_report")
skip = EmptyOperator(task_id="skip_monthly")
join = EmptyOperator(task_id="join", trigger_rule="none_failed_min_one_success")

is_month_end() >> [monthly, skip] >> join
```

```
                  ┌─▶ monthly_report ─┐
 is_month_end ────┤                   ├──▶ join
                  └─▶ skip_monthly ───┘   (skipped 경로가 있으므로 trigger_rule 변경 필수)
```

> 💡 분기 뒤 합류 태스크를 기본 `all_success`로 두면 **skipped가 전파되어 합류 태스크도 skip**된다. 단골 실수.

조건이 거짓이면 **뒤를 전부 건너뛰는** 단순 케이스는 `@task.short_circuit`:

```python
@task.short_circuit
def has_new_data(ds=None) -> bool:
    return row_count(ds) > 0      # False면 하류 전부 skip
```

## 5.4 TaskGroup — UI에서 묶어 보기

기능상 의미는 없고 **가독성**을 위한 그룹. Grid/Graph 뷰에서 접었다 펼 수 있다.

```python
from airflow.sdk import task_group

@task_group
def load_marts():
    @task
    def load_sales(): ...
    @task
    def load_users(): ...
    load_sales()
    load_users()

extract() >> load_marts() >> notify()
```

> ⚠️ 2.x 의 `SubDagOperator`는 3.x에서 제거됐다. 옛 코드에서 보이면 TaskGroup으로 이해하면 된다.

## 5.5 동적 태스크 매핑 — 런타임에 개수가 정해지는 태스크

"오늘 들어온 파일 개수만큼", "국가 리스트만큼" 같은 태스크를 반복문 없이 만든다.

```python
@task
def list_countries() -> list[str]:
    return ["KR", "JP", "US"]            # 실행 시점에 결정되는 리스트

@task
def build_report(country: str, ds=None):
    print(f"{ds} {country} 리포트 생성")

build_report.expand(country=list_countries())     # → 태스크 3개로 펼쳐짐
# 고정 인자 + 매핑 인자
build_report.partial(ds="2026-10-22").expand(country=["KR", "JP"])
```

UI에서는 `build_report [3]` 처럼 하나로 보이고, 클릭하면 Map Index별 인스턴스가 나온다. 하나만 실패하면 **그것만** 재실행할 수 있다.

> ❌ 반대로 DAG 파일 최상단에서 `for` 문으로 DB를 조회해 태스크를 만드는 방식은 파싱마다 DB 조회가 일어나므로 피하자. 정적인 리스트(코드에 박힌 상수)라면 `for` 루프도 괜찮다.

## 5.6 DAG 간 연결

| 방법 | 성격 |
|---|---|
| `TriggerDagRunOperator` | 상류 DAG가 하류 DAG를 **밀어서** 실행 (push) |
| `ExternalTaskSensor` | 하류 DAG가 상류 DAG의 태스크 완료를 **기다림** (pull) |
| **Asset** 스케줄 | "이 데이터가 갱신되면 실행" — 3.x 권장 (06장) |

## ✅ 체크포인트
- 분기 후 합류 태스크가 계속 skipped 되는 이유는?
- 실패해도 무조건 돌아야 하는 정리 태스크의 trigger_rule은?
- 국가 수가 매일 바뀌는 리포트는 어떻게 만드나?
