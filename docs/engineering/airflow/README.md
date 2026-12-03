# Airflow

> 기준 버전: **Apache Airflow 3.x** (2.x와 다른 점은 각 장에 `⚠️ 2.x` 로 표시)

데이터 분석 실무에서 자주 다루는 Airflow를 간단하게 정리한 포스트들이다. Python 문법은 이미 이해하고 있다는 전제로, Airflow의 핵심 개념들을 소개한다.

## 목차

| 모듈                                                           | 핵심 질문                                          |
| -------------------------------------------------------------- | -------------------------------------------------- |
| [01. Airflow란 무엇인가](docs/01-what-is-airflow.md)            | 왜 cron이 아니라 Airflow인가? 구성 요소는?         |
| [02. 첫 DAG 해부하기](docs/02-first-dag.md)                     | DAG / Task / Operator 는 각각 무엇인가?            |
| [03. 시간의 개념 ★가장 중요](docs/03-time-and-scheduling.md)   | `logical_date`, data interval, catchup, backfill |
| [04. 데이터 주고받기](docs/04-data-passing.md)                  | XCom, Jinja 템플릿, Variable, Connection           |
| [05. 흐름 제어](docs/05-control-flow.md)                        | 의존성, 분기, Trigger Rule, TaskGroup, 동적 매핑   |
| [06. 기다리기: Sensor와 Asset](docs/06-sensors-and-assets.md)   | "데이터가 도착하면 실행"은 어떻게?                 |
| [07. 운영과 장애 대응](docs/07-operations.md)                   | UI 읽기, 로그, 재시도, Clear, 알림                 |
| [08. 베스트 프랙티스 &amp; 치트시트](docs/08-best-practices.md) | 분석가가 자주 하는 실수와 정답 패턴                |

## Airflow란?

**Airflow는 "언제(schedule) / 무엇을(task) / 어떤 순서로(dependency)" 실행할지를 파이썬 코드(DAG)로 선언하면, 스케줄러가 그것을 날짜별 실행(DAG Run)으로 찍어내고 실패·재시도·이력을 관리해주는 오케스트레이터다.**

Airflow는 데이터를 "처리"하는 도구가 아니라 처리 작업을 "지휘"하는 도구라는 점을 하루 내내 기억하자.

## (선택) 로컬에서 띄워보기

코드 미리보기를 직접 돌려보고 싶다면:

```bash
python -m venv .venv && source .venv/bin/activate
pip install "apache-airflow==3.1.0" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.1.0/constraints-3.12.txt"
airflow standalone          # http://localhost:8080 , 계정/비번은 터미널 출력 참고
# DAG 파일은 ~/airflow/dags/ 에 넣으면 자동 인식
```

> 버전 번호/파이썬 버전은 설치 시점에 맞게 바꾸면 된다. 회사 환경(MWAA, Cloud Composer, Astronomer 등)이 있다면 그쪽을 쓰는 게 낫다.
