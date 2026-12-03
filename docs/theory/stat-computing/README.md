# 통계 계산 (Julia)

통계 방법론을 패키지 없이 Julia 표준 라이브러리만으로 직접 구현하며 정리한 자료이다. `lm()`이나 `glm()` 한 줄 뒤에서 일어나는 계산을 수식과 코드로 함께 따라가고, 그 과정에서 마주치는 수치 계산의 문제도 함께 다룬다. 다루는 주제는 다음과 같다.

- **난수 생성** (역변환법, Box–Muller, 기각법, 포아송 과정)
- **몬테카를로 적분** (대조변수, 통제변수, 중요도 표집)
- **OLS와 선형대수** (QR 분해, 조건수, 이분산-강건 표준오차)
- **최대우도추정** (뉴턴–랩슨, 경사상승법, 평균 한계효과)
- **부트스트랩** (백분위수·basic 신뢰구간, pairs 부트스트랩, 커버리지 시뮬레이션)
- **EM 알고리즘** (가우시안 혼합모형, log-sum-exp, BIC)
- **MCMC** (메트로폴리스–헤이스팅스, 깁스 샘플러, 유효 표본 크기)
- **비모수 추정** (커널 밀도추정, 대역폭 선택, Nadaraya–Watson 회귀)
- **도구변수와 GMM** (2SLS, 약한 도구변수, Hansen J 검정)
- **정규화 회귀** (Ridge, Lasso, 좌표하강법, KKT 조건, 교차검증)

## 코드 실행

[juliaup](https://github.com/JuliaLang/juliaup)으로 Julia를 설치한다. Julia 1.10 이상이면 되고, 예제는 1.12에서 실행했다.

```bash
curl -fsSL https://install.julialang.org | sh      # macOS / Linux
winget install julia -s msstore                    # Windows
```

추가 패키지는 필요 없다. 직접 구현하는 것이 목적이라 표준 라이브러리(`Statistics`, `Random`, `LinearAlgebra`, `Printf`)만 쓴다.

## 목차

각 장은 다른 이론 자료와 같은 세 부분으로 되어 있다. **Part 1**은 방법론이 등장한 배경과 쓰임새, **Part 2**는 핵심 수식과 가정, **Part 3**은 그대로 실행할 수 있는 Julia 코드와 출력 해석이다. 어느 장이든 따로 읽을 수 있지만, 00장은 처음에 보는 것을 권한다.

- **[00. Julia 워밍업](00_julia_warmup/README.md)**
    - 브로드캐스팅, 난수 생성기 관리, 파국적 상쇄와 Welford 알고리즘. R·Python 문법 대응표.
- **[01. 난수 생성](01_random_variate_generation/README.md)**
    - 균등난수 하나로 지수·정규·베타 분포와 포아송 과정을 만드는 방법.
- **[02. 몬테카를로 적분과 분산 감소 기법](02_monte_carlo/README.md)**
    - 몬테카를로 표준오차, 세 가지 분산 감소 기법, Black–Scholes 옵션 가격.
- **[03. OLS와 선형대수](03_ols_linear_algebra/README.md)**
    - 정규방정식과 QR 분해, 조건수, HC0/HC1 샌드위치 표준오차, Mincer 임금 방정식.
- **[04. 최대우도추정과 뉴턴–랩슨](04_mle_newton/README.md)**
    - 로지스틱 회귀의 스코어와 헤시안, 뉴턴–랩슨과 경사상승법, 수치미분 검산, 평균 한계효과.
- **[05. 부트스트랩](05_bootstrap/README.md)**
    - 플러그인 원리, 부트스트랩 신뢰구간, 회귀의 pairs 부트스트랩, 지니계수, 커버리지 시뮬레이션.
- **[06. EM 알고리즘](06_em_algorithm/README.md)**
    - 가우시안 혼합모형의 E-step과 M-step, log-sum-exp, BIC로 성분 개수 고르기.
- **[07. MCMC](07_mcmc/README.md)**
    - 랜덤워크 메트로폴리스, 유효 표본 크기, 깁스 샘플러를 이용한 변화점 분석.
- **[08. 비모수 추정](08_nonparametric/README.md)**
    - 커널 밀도추정, Silverman 규칙과 교차검증, Nadaraya–Watson 회귀와 엥겔 곡선.
- **[09. 도구변수와 GMM](09_iv_gmm/README.md)**
    - 내생성과 2SLS, 약한 도구변수 진단, 효율적 2단계 GMM과 Hansen J 검정.
- **[10. 정규화 회귀](10_regularization/README.md)**
    - Ridge와 Lasso, soft thresholding과 좌표하강법, KKT 조건, 교차검증.

## 더 읽을거리

- Givens & Hoeting, *Computational Statistics* (2nd ed.). 이 시리즈 주제 대부분을 다루는 표준 교재이다.
- Robert & Casella, *Monte Carlo Statistical Methods*. 01, 02, 07장.
- Efron & Hastie, *Computer Age Statistical Inference*. 05, 10장.
- Hansen, *Econometrics*. 03, 09장.
- Hastie, Tibshirani & Wainwright, *Statistical Learning with Sparsity*. 10장.
- Nocedal & Wright, *Numerical Optimization*. 04장의 최적화를 더 깊게.
