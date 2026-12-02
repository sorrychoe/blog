# A/B 테스트와 인과추론

데이터 분석가를 위해 A/B 테스트(온라인 통제 실험)의 통계와, 무작위 실험이 불가능할 때의 인과추론을 Python과 Jupyter Notebook으로 깊이 있게 정리한 자료이다. 각 노트북은 **핵심 논문의 이론**, **바닥부터의 직접 구현**, 그리고 실제 제품 조직에서 그 방법이 어떻게 쓰이고 또 어떻게 오용되는지를 다루는 **"이론과 실무"** 절로 구성된다. 다루는 주제는 다음과 같다.

- **가설검정** (z-검정, Welch의 t-검정, 신뢰구간, 부트스트랩)
- **검정력 분석과 표본 크기** (MDE, Type S/M 오류)
- **실험 타당성** (A/A 테스트, 표본 비율 불일치(SRM), 신기 효과)
- **Peeking과 순차 검정** (Pocock, O'Brien-Fleming, mSPRT / 항상 유효한 p-값)
- **다중검정** (Bonferroni, Holm, Benjamini-Hochberg)
- **거짓 발견율(FDR)** (BY, Storey q-값, local fdr, 온라인 FDR / LORD++, 거짓 양성 위험)
- **CUPED** (실험 전 데이터를 이용한 분산 감소)
- **델타 방법** (비율 지표, 변화율 신뢰구간)
- **베이지안 A/B 테스트** (베타-이항 모형, 기대 손실, 선택적 중단)
- **준실험** (이중차분법, 합성 통제법, CausalImpact 방식의 BSTS, 회귀 불연속 설계)
- **인과추론** (DAG, 성향 점수, IPW, 이중 강건 / Double ML, 도구변수)

## 시작하기

### 준비물

- **Make**: 환경을 구성하기 전에 `Make`가 설치되어 있어야 한다.
  **Windows 사용자**는 [이 안내](https://gnuwin32.sourceforge.net/packages/make.htm)를 참고해 `Make`를 설치하자.

- `PATH`에 잡혀 있는 **Python 3**와 `pip`.

### 설치

1. 저장소를 내려받는다.
   ```bash
   git clone https://github.com/sorrychoe/ab-test-theory.git
   cd ab-test-theory
   ```

2. 초기 설정을 한다.
   ```bash
   make init
   ```

3. 의존성을 설치한다.
   ```bash
   make install
   ```

4. (선택) 데이터셋을 다시 생성한다. 이미 포함되어 있고, 생성 결과는 항상 같다.
   ```bash
   make data
   ```

이제 A/B 테스트 노트북을 살펴볼 준비가 끝났다.

## 데이터셋

A/B 테스트 노트북들은 하나의 합성 데이터셋 `notebook/data/ab_test_data.csv`(사용자 40,000명, `notebook/src/generate_data.py`로 생성)를 함께 쓴다.

- **시나리오:** 한 이커머스 회사가 새로 디자인한 상품 페이지를 기존 페이지와 14일 동안 비교한다. 무작위 배정 단위는 사용자이다.
- **컬럼:** `user_id`, `assign_date`, `group`, `platform`, `is_new_user`, 실험 전 60일의 `pre_sessions` / `pre_orders` / `pre_revenue`, 실험 기간의 `sessions`, `page_views`, `clicks`, `orders`, `converted`, `revenue`.
- **알려진 정답:** 처치는 구매율을 1.06배(신규 사용자는 1.12배)로 높이고 클릭 확률을 +0.4%p 올린다. 세션 수에는 영향이 없다. 정답을 알고 있으므로 각 노트북에서 방법론이 그 정답을 찾아내는지 확인할 수 있다. 예를 들어 단순한 검정은 실제 전환율 상승을 놓치고(검정력 부족), CUPED는 같은 데이터에서 매출 효과를 찾아낸다.

두 인과추론 노트북은 `notebook/src/generate_causal_data.py`로 만든, 무작위 배정이 아닌 데이터셋 세 개를 쓴다. 역시 정답이 알려져 있다.

- `geo_panel.csv` — 40개 지역의 주간 매출. 가장 큰 8개 시장에 무료 배송을 도입했고(+4%), 빠르게 성장하는 한 지역에서 새 앱을 시범 운영했다(+6%).
- `vip_threshold.csv` — 지난 분기 구매액이 500 이상이면 VIP가 된다. VIP가 되면 경계값에서 다음 분기 구매액이 +40 늘어난다.
- `membership.csv` — 사용자가 유료 멤버십 가입을 스스로 선택한다(실제 ATE 15, ATT 18.8). 무작위로 발송한 프로모션 이메일이 도구변수 역할을 한다(실제 LATE 14.9).

## 노트북 목록

1–9번 노트북은 실험의 생애주기인 **설계 → 검증 → 모니터링 → 분석 → 의사결정** 순서를 따른다. 10–11번은 **무작위 배정이 불가능할 때** 할 수 있는 일을 다룬다. 각 노트북은 *배경*, *핵심 개념*(수식), *예제*(구현), *이론과 실무* 네 부분으로 되어 있다.

1. **[가설검정](notebook/Hypothesis_Testing.md)**
    - 이표본 검정, 신뢰구간, 부트스트랩의 이론과 Python 예제. 통계적 유의성과 실질적 유의성의 차이.
2. **[검정력 분석](notebook/Power_Analysis.md)**
    - 표본 크기 / MDE 계산과 시뮬레이션 검증. 승자의 저주(Gelman & Carlin, 2014).
3. **[실험 타당성](notebook/Experiment_Validity.md)**
    - A/A 테스트, SRM 탐지(Fabijan et al., 2019), 신기 효과. 결과를 읽기 전 신뢰도 점검표.
4. **[Peeking과 순차 검정](notebook/Peeking_and_Sequential_Testing.md)**
    - 집단 순차 경계와 mSPRT의 항상 유효한 p-값(Johari et al., 2015).
5. **[다중검정](notebook/Multiple_Testing.md)**
    - FWER/FDR 통제(Holm, 1979; Benjamini & Hochberg, 1995). 지표 위계와 세그먼트 분석.
6. **[거짓 발견율](notebook/False_Discovery_Rate.md)**
    - BY, Storey의 적응형 BH와 q-값, Efron의 local fdr(2008), LORD++를 이용한 온라인 FDR(Javanmard & Montanari, 2018; Ramdas et al., 2017), 실험 프로그램 전체의 거짓 양성 위험.
7. **[CUPED](notebook/CUPED.md)**
    - CUPED(Deng et al., 2013)와 그 회귀(ANCOVA) 형태.
8. **[델타 방법](notebook/Delta_Method.md)**
    - 비율 지표와 변화율에 대한 델타 방법(Deng, Knoblich & Lu, 2018).
9. **[베이지안 A/B 테스트](notebook/Bayesian_AB_Testing.md)**
    - 베타-이항 검정, 기대 손실 기반 의사결정(Stucchio, 2015), 선택적 중단(Deng, 2016).
10. **[준실험](notebook/Quasi_Experiments.md)**
    - 이벤트 스터디를 곁들인 이중차분법(Card & Krueger, 1994; Goodman-Bacon, 2021), 위약 추론을 곁들인 합성 통제법(Abadie et al., 2010), CausalImpact 방식의 구조적 시계열 반사실(Brodersen et al., 2015), 회귀 불연속 설계(Imbens & Lemieux, 2008).
11. **[인과추론](notebook/Causal_Inference.md)**
    - DAG와 보정 집합(Pearl, 2009), 성향 점수 매칭/IPW, 이중 강건 Double ML(Chernozhukov et al., 2018), 도구변수 / LATE(Imbens & Angrist, 1994).

각 노트북의 코드 셀은 `notebook/src/` 아래에 일반 스크립트로도 들어 있다(예: `notebook/src/CUPED.py`). Jupyter 밖에서 실행하거나 비교해 보고 싶을 때 쓰면 된다. 데이터 경로가 `notebook/` 기준이므로 그 안에서 실행하자(예: `cd notebook && python3 src/CUPED.py`).

## 참고 논문

각 노트북이 구현한 논문은 [참고 논문](article/README.md)에 DOI 링크로 정리되어 있다.

## 작성자

- [@sorrychoe](https://www.github.com/sorrychoe)

## 문의

사용 중 문제가 있으면 GitHub 이슈로 남겨 주자.
