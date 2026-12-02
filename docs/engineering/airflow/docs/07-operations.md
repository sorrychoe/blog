# 07. 운영과 장애 대응

분석가가 Airflow를 "핸들링"한다는 건 대부분 이 장의 일이다: **실패를 발견하고 → 원인을 찾고 → 고치고 → 다시 돌린다.**

## 7.1 UI 핵심 화면

| 화면 | 언제 보나 |
|---|---|
| **DAGs 목록** | 전체 상태, 일시정지(Pause) 토글, 최근 실패 |
| **Grid** ★ | 날짜(열) × 태스크(행). 장애 대응의 출발점 |
| **Graph** | 태스크 간 의존 관계 확인 |
| **Task Instance 상세 → Logs** ★ | 에러 메시지, 실행된 쿼리 |
| **Task Instance 상세 → Rendered Template** | 템플릿이 실제로 어떻게 치환됐는지 |
| **Code** | 현재 배포된 DAG 코드 (내 로컬 코드와 다를 수 있음!) |
| **Assets** | 데이터 생산/소비 관계 |
| **Admin → Variables / Connections** | 설정값, 접속 정보 |

> 💡 새로 배포한 DAG는 기본적으로 **Paused(일시정지)** 상태일 수 있다. "왜 안 돌지?" → 토글부터 확인.

## 7.2 장애 대응 루틴

```
1. Grid에서 첫 번째 빨간 칸(failed) 찾기  ← upstream_failed(주황)는 결과일 뿐
2. Logs 탭에서 맨 아래 Traceback 확인
3. 원인 분류
   ├─ 일시적 (네트워크, 락, 원천 지연)      → 그냥 Clear (재실행)
   ├─ 데이터 문제 (원천 누락/이상치)         → 원천 확인 후 Clear
   ├─ 코드/SQL 버그                         → 수정·배포 후 Clear
   └─ 설정 문제 (Connection, 권한, 패키지)  → 관리자/엔지니어 협업
4. Clear 할 범위 결정 (아래 7.3)
5. 성공 확인 + 하류 리포트/대시보드 영향 공지
```

### 자주 보는 에러와 의미

| 로그 메시지 | 의미 |
|---|---|
| `ModuleNotFoundError` | 워커에 패키지가 없음 (내 PC엔 있어도!) |
| `The conn_id 'xxx' isn't defined` | Connection 미등록 / 오타 |
| `Task exited with return code -9` / `Negsignal.SIGKILL` | 메모리 초과(OOM)로 강제 종료 → 데이터 처리량 줄이거나 DW로 넘기기 |
| `AirflowSensorTimeout` | 센서 timeout 초과 → 원천 지연 확인 |
| `Task timed out` | `execution_timeout` 초과 |
| UI 상단 "Broken DAG" 배너 | DAG 파일 파싱 실패 → 태스크가 아니라 **파일 자체** 문제 |

## 7.3 Clear — Airflow식 "다시 돌리기"

Clear는 Task Instance의 상태를 지워서 스케줄러가 **다시 실행하게** 만든다. (그래서 03장의 멱등성이 중요하다)

| Clear 옵션 | 의미 |
|---|---|
| (기본) | 선택한 태스크만 |
| **Downstream** | 선택 태스크 + 그 하류 전부 ← 가장 많이 씀 |
| Upstream | 선택 태스크 + 그 상류 |
| Past / Future | 이전/이후 날짜 Run의 같은 태스크까지 |
| Only failed | 실패한 것만 |

```bash
# CLI로 9월 한 달간 집계 태스크 이후를 재실행
airflow tasks clear daily_sales_report \
  --task-regex "aggregate" --downstream \
  --start-date 2026-09-01 --end-date 2026-09-30
```

그 밖의 조치:

- **Mark Success / Mark Failed**: 실행 없이 상태만 바꿈. "이미 수동으로 처리했다" 같은 경우. 남용 금지.
- **Pause**: 문제 해결 전까지 새 Run 생성을 멈춤.
- **Trigger**: 수동 실행 (Params 입력 가능).

## 7.4 재시도와 타임아웃 — 예방 설정

```python
from datetime import timedelta

default_args = {
    "retries": 2,                              # 실패 시 2번 더 시도
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,         # 5분, 10분, 20분...
    "execution_timeout": timedelta(hours=1),   # 1시간 넘으면 강제 실패
}

@dag(..., default_args=default_args, max_active_runs=1)
def daily_sales_report(): ...
```

- `retries`는 **일시적 오류**에 효과적. SQL 문법 오류는 몇 번을 재시도해도 실패한다.
- `execution_timeout` 없으면 멈춘 쿼리가 며칠씩 슬롯을 점유할 수 있다.

## 7.5 실패 알림

```python
def notify_failure(context):
    ti = context["ti"]
    msg = f":red_circle: {ti.dag_id}.{ti.task_id} 실패\nlog: {ti.log_url}"
    send_slack(msg)          # 팀에서 쓰는 슬랙/메일 함수 or Slack provider

default_args = {
    "on_failure_callback": notify_failure,     # 태스크 실패 시
}

@dag(..., on_failure_callback=notify_failure)  # DAG Run 실패 시
```

| 콜백 | 시점 |
|---|---|
| `on_failure_callback` | 실패 (재시도 모두 소진 후) |
| `on_retry_callback` | 재시도 들어갈 때 |
| `on_success_callback` | 성공 |

> ⚠️ 2.x 의 `sla` / `sla_miss_callback` 은 3.x에서 제거됐다. "몇 시까지 안 끝나면 알림"은 3.1+의 Deadline Alerts 또는 별도 모니터링 DAG로 처리한다.

## 7.6 자원 조절: pool, 동시성

| 설정 | 의미 | 예시 |
|---|---|---|
| `max_active_runs` (DAG) | 동시에 도는 Run 수 | 백필 시 DW 부하 제한 |
| `max_active_tasks` (DAG) | DAG 내 동시 태스크 수 | |
| `pool` (Task) | 여러 DAG가 공유하는 슬롯 | `pool="dw_heavy"` 로 무거운 쿼리 동시 3개 제한 |
| `priority_weight` (Task) | 슬롯 경쟁 시 우선순위 | 경영진 리포트 우선 |

## ✅ 체크포인트
- Grid에 빨강 1칸과 주황 5칸이 있다. 어디부터 보나?
- 집계 SQL을 고쳤다. 지난 3일치를 다시 반영하려면 어떤 Clear를?
- `SIGKILL`로 죽은 pandas 태스크, 재시도 횟수를 늘리면 해결되나?
