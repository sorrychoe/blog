# 09. 도구변수와 GMM

## Part 1. 방법론 배경

### 개요

- 설명변수가 오차항과 상관되어 있으면(내생성) OLS는 표본이 아무리 커도 참값으로 가지 않는다. 도구변수(IV)는 설명변수의 변동 중 오차와 무관한 부분만 골라 써서 이 문제를 푼다.

- 일반화적률법(GMM)은 도구변수 추정을 적률조건의 틀로 일반화하고, 도구가 남을 때 모형을 검정하는 방법까지 제공한다. 이 장에서는 2SLS, 약한 도구변수 진단, 효율적 2단계 GMM과 Hansen J 검정을 구현한다.

### 도구변수와 GMM 이전에는

#### 1. 통제변수 추가
- 누락된 변수를 회귀식에 넣어 편향을 줄였다. 능력처럼 관측할 수 없는 변수는 넣을 방법이 없다.

#### 2. OLS 결과를 상한이나 하한으로 해석
- 편향의 방향만 추측해 해석했다. 크기를 알 수 없고, 측정오차처럼 편향 방향이 반대인 요인이 섞이면 추측도 어렵다.

### 도구변수와 GMM의 등장

- Hansen, L. P.(1982)의 논문 *"Large Sample Properties of Generalized Method of Moments Estimators"* 에서 GMM의 일치성, 점근 정규성, 효율적 가중행렬, 과대식별 검정(J 검정)이 정리되었다.

- Angrist, J. D., & Krueger, A. B.(1991)의 논문 *"Does Compulsory School Attendance Affect Schooling and Earnings?"* 는 출생 분기를 도구변수로 교육 수익률을 추정해, 자연실험을 이용한 도구변수 연구의 대표 사례가 되었다.

- Staiger, D., & Stock, J. H.(1997)의 논문 *"Instrumental Variables Regression with Weak Instruments"* 는 도구변수가 약할 때 2SLS가 심하게 편향되고 추론이 무너진다는 것을 보이고, 1단계 F 통계량 기준을 제시했다.

### 활용 분야

- 교육 수익률, 수요·공급 추정(가격의 내생성), 정책 효과 평가, 의료 분야의 멘델 무작위 분석, A/B 테스트에서 처치 순응이 불완전할 때의 효과 추정(LATE)에 쓰인다.

## Part 2. 핵심 개념

### 내생성

$$
y_i = x_i'\beta + u_i,\qquad E[x_iu_i] \ne 0 \;\Longrightarrow\; \hat\beta_{OLS} \xrightarrow{p} \beta + E[x_ix_i']^{-1}E[x_iu_i] \ne \beta
$$

- 내생성은 주로 세 가지 원인에서 생긴다.

  - **누락변수**: 능력이 교육과 임금에 모두 영향을 준다.
  - **동시성**: 가격과 수량이 수요와 공급에서 동시에 결정된다.
  - **측정오차**: 설명변수에 오차가 섞이면 계수가 0 쪽으로 줄어든다(감쇠편향).

### 도구변수의 두 조건

- **관련성**: $E[z_ix_i']$가 full rank이다. 도구 $z$가 $x$를 충분히 움직여야 한다. 데이터로 검정할 수 있다.

- **외생성(배제제약)**: $E[z_iu_i] = 0$이다. $z$는 $x$를 통해서만 $y$에 영향을 줘야 한다. 일반적으로 데이터로 검정할 수 없고, 연구 설계로 정당화해야 한다.

```
   z ──▶ x ──▶ y
          ▲   ▲
          └ u ┘      z에서 y로 가는 직접 경로가 있으면 안 된다
```

### 2SLS

$$
\hat\beta_{2SLS} = (X'P_ZX)^{-1}X'P_Zy,\qquad P_Z = Z(Z'Z)^{-1}Z'
$$

- OLS를 두 번 하는 것으로 볼 수 있다.

  1. 1단계: $X$를 $Z$에 회귀해 $\hat X = P_ZX$를 얻는다. 외생적인 변동만 남긴다.
  2. 2단계: $y$를 $\hat X$에 회귀한다.

- 2단계 회귀에서 소프트웨어가 출력하는 표준오차는 틀린다. 잔차를 $y - \hat X\hat\beta$로 계산하기 때문이다. 올바른 잔차는 $\hat u = y - X\hat\beta$이다.

### 약한 도구변수

- 도구가 $x$를 거의 설명하지 못하면 2SLS는 OLS 방향으로 편향되고, 분포가 정규분포와 멀어져 표준오차와 신뢰구간을 믿을 수 없다.

- 1단계 회귀에서 제외된 도구변수들의 결합 F 통계량으로 진단한다. F < 10이면 약한 도구를 의심한다(Staiger & Stock, 1997). 최근에는 더 엄격한 기준도 많이 쓴다.

### GMM과 Hansen J 검정

- 적률조건 $E[z_i(y_i - x_i'\beta)] = 0$($L$개 식, $K$개 미지수)에서 가중 이차형식을 최소화한다.

$$
\hat\beta_{GMM} = \arg\min_\beta\; \bar g(\beta)'\,W\,\bar g(\beta),\qquad \bar g(\beta) = \frac1n Z'(y - X\beta)
$$

| 가중행렬 $W$ | 결과 |
|---|---|
| $(Z'Z/n)^{-1}$ | 2SLS (동분산일 때 효율적) |
| $\hat S^{-1}$, $\hat S = \frac1n\sum\hat u_i^2z_iz_i'$ | 효율적 2단계 GMM (이분산에서도 효율적) |

- 과대식별($L > K$)이면 남는 적률조건으로 모형을 검정할 수 있다.

$$
J = n\,\bar g(\hat\beta)'\,\hat S^{-1}\,\bar g(\hat\beta) \;\xrightarrow{d}\; \chi^2_{L-K}\quad(H_0: \text{모든 적률조건이 성립})
$$

- J 검정은 도구들이 서로 일관된지를 볼 뿐이다. 모든 도구가 같은 방향으로 오염되어 있으면 잡아내지 못한다.

### 수치 계산에서 주의할 점

- $P_Z$는 $n\times n$ 행렬이다. $n = 10^6$이면 원소가 $10^{12}$개, 메모리로 8TB이다.

- $P_Z$는 대칭이고 멱등($P_Z^2 = P_Z$)이므로 다음처럼 계산하면 $O(nL)$ 메모리로 충분하다.

$$
X'P_ZX = \hat X'\hat X,\qquad \hat X = Z(Z\backslash X)
$$

- 수식은 행렬로 쓰되, 계산은 큰 행렬을 만들지 않고 하는 것이 계량 프로그래밍의 기본 원칙이다. 03장 샌드위치 표준오차에서 대각행렬을 피한 것도 같은 이유이다.

### 핵심 가정

- 도구변수가 관련성과 외생성을 모두 만족한다.

- 처치 효과가 사람마다 다르면, 2SLS는 도구에 반응해 처치를 바꾼 사람들의 평균 효과(LATE)를 추정한다. 전체 평균 효과와 다를 수 있다.

### 장점

- 관측할 수 없는 교란 요인이 있어도 인과 효과를 일치 추정할 수 있다.

- GMM은 적률조건만 있으면 쓸 수 있어 선형 IV, 동적 패널, 구조모형까지 같은 틀로 다룬다.

## Part 3. 예제

### 코드에 앞서

- 관측할 수 없는 능력이 교육과 임금에 모두 영향을 주는 데이터 5,000건을 시뮬레이션한다. 참 교육 수익률은 0.08이다.

- 도구변수는 두 개이다. 근처에 대학이 있는지(이진)와 학자금 지원 정도(연속)이며, 둘 다 능력과 무관하고 교육을 통해서만 임금에 영향을 준다.

### 주의 사항

- 약한 도구변수 예제는 별도의 데이터를 만들어, 대학 근접성이 교육에 주는 효과를 0.03으로 아주 작게 설정했다.

### 1) OLS와 2SLS

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(10)
n = 5_000
ability = randn(rng, n)                          # 관측되지 않는 능력
z1 = Float64.(rand(rng, n) .< 0.5)               # 도구변수 1: 근처에 대학이 있는가
z2 = randn(rng, n)                               # 도구변수 2: 학자금 지원 정도
educ = 12 .+ 1.0 .* z1 .+ 0.5 .* z2 .+ 1.5 .* ability .+ randn(rng, n)
logw = 1 .+ 0.08 .* educ .+ 0.2 .* ability .+ 0.3 .* randn(rng, n)   # 참 교육 수익률 = 0.08
X = hcat(ones(n), educ); Z = hcat(ones(n), z1, z2); y = logw
b_ols = X \ y
Xhat = Z * (Z \ X)
b_2sls = Xhat \ y
e = y - X * b_2sls                               # 잔차는 원래 X로 계산해야 한다
se_2sls = sqrt.(diag(sum(abs2, e)/(n - 2) .* inv(Xhat'Xhat)))
e_wrong = y - Xhat * b_2sls                      # 흔한 실수: 2단계 회귀의 잔차를 그대로 사용
se_wrong = sqrt.(diag(sum(abs2, e_wrong)/(n - 2) .* inv(Xhat'Xhat)))
@printf("교육 수익률: OLS %.4f, 2SLS %.4f (참값 0.08)\n", b_ols[2], b_2sls[2])
@printf("2SLS 표준오차: 올바른 계산 %.4f, 2단계 잔차를 쓴 계산 %.4f\n", se_2sls[2], se_wrong[2])
```

```
교육 수익률: OLS 0.1607, 2SLS 0.0820 (참값 0.08)
2SLS 표준오차: 올바른 계산 0.0070, 2단계 잔차를 쓴 계산 0.0087
```

- 능력이 교육과 임금을 함께 올리므로 OLS는 교육 수익률을 두 배 가까이(0.161) 과대추정한다. 2SLS는 참값에 가까운 0.082를 준다.

- 2단계 회귀의 잔차로 표준오차를 계산하면 틀린 값이 나온다. 잔차는 반드시 원래 $X$로 계산해야 한다.

### 2) 1단계 F 통계량과 약한 도구변수

```julia
function first_stage_F(xend, Z)
    g = Z \ xend; r1 = sum(abs2, xend - Z*g)
    r0 = sum(abs2, xend .- mean(xend)); q = size(Z, 2) - 1
    ((r0 - r1) / q) / (r1 / (length(xend) - size(Z, 2)))
end
@printf("1단계 F = %.1f\n", first_stage_F(educ, Z))
educ_w = 12 .+ 0.03 .* z1 .+ 1.5 .* ability .+ randn(rng, n)
y_w = 1 .+ 0.08 .* educ_w .+ 0.2 .* ability .+ 0.3 .* randn(rng, n)
Zw = hcat(ones(n), z1); Xw = hcat(ones(n), educ_w)
b_w = (Zw * (Zw \ Xw)) \ y_w
@printf("약한 도구변수: 1단계 F = %.1f, 2SLS 추정치 %.3f (참값 0.08)\n", first_stage_F(educ_w, Zw), b_w[2])
```

```
1단계 F = 400.6
약한 도구변수: 1단계 F = 0.2, 2SLS 추정치 0.529 (참값 0.08)
```

- 1단계 F가 400이면 강한 도구이다.

- F가 0.2인 약한 도구로 추정하면 0.529처럼 크게 빗나간다. 점추정치만 보면 이 문제를 알 수 없으므로 1단계 F를 반드시 함께 보고해야 한다.

### 3) 효율적 2단계 GMM과 Hansen J 검정

```julia
W1 = inv(Z'Z / n)
gmm(W) = (X' * Z * W * Z' * X) \ (X' * Z * W * Z' * y)
b1 = gmm(W1)
u = y - X*b1
S = (Z .* u)' * (Z .* u) / n
b2 = gmm(inv(S))
gbar = Z' * (y - X*b2) / n
J = n * gbar' * inv(S) * gbar
@printf("2단계 GMM 수익률 %.4f, Hansen J = %.3f (자유도 1, 5%% 임계값 3.84)\n", b2[2], J)
```

```
2단계 GMM 수익률 0.0820, Hansen J = 0.022 (자유도 1, 5% 임계값 3.84)
```

- 도구가 2개, 내생변수가 1개라 과대식별 제약이 1개 있다.

- J = 0.022로 5% 임계값 3.84보다 훨씬 작아, 두 도구가 서로 일관된다는 가설을 기각할 근거가 없다.

---

이전 장 ← [08. 비모수 추정](../08_nonparametric/) · 다음 장 → [10. 정규화 회귀](../10_regularization/)
