# 03. OLS와 선형대수

## Part 1. 방법론 배경

### 개요

- 최소제곱법(OLS)은 회귀분석의 출발점이다. 교과서의 $\hat\beta = (X'X)^{-1}X'y$는 짧지만, 이 식을 그대로 코딩하면 수치적으로 위험할 수 있다.

- 이 장에서는 정규방정식과 QR 분해라는 두 가지 계산법을 비교하고, 고전적 표준오차와 이분산-강건 표준오차(샌드위치 추정량)를 직접 구현한다.

### QR 분해와 강건 표준오차 이전에는

#### 1. 정규방정식을 그대로 풀기
- $X'X$를 만든 뒤 역행렬을 곱했다. 계산은 빠르지만 $X'X$를 만드는 순간 조건수가 제곱이 되어, 변수의 단위가 크게 다르거나 다중공선성이 있으면 정확도를 크게 잃는다.

#### 2. 동분산을 가정한 표준오차
- 오차의 분산이 모든 관측치에서 같다고 가정했다. 실제 데이터, 특히 임금이나 소득 데이터에서는 이 가정이 거의 성립하지 않아 표준오차가 틀어진다.

### QR 분해와 강건 표준오차의 등장

- Businger, P., & Golub, G. H.(1965)의 논문 *"Linear Least Squares Solutions by Householder Transformations"* 에서 $X'X$를 만들지 않고 QR 분해로 최소제곱 문제를 푸는 방법이 정리되었다. R의 `lm()`과 Stata의 `regress`가 이 방식(또는 변형)을 쓴다.

- White, H.(1980)의 논문 *"A Heteroskedasticity-Consistent Covariance Matrix Estimator and a Direct Test for Heteroskedasticity"* 에서 오차 분산의 형태를 몰라도 일치하는 표준오차, 즉 샌드위치 추정량이 제안되었다.

### 활용 분야

- 모든 선형회귀 분석의 계산 엔진이다. 계량경제학에서는 강건 표준오차를 기본으로 보고하는 것이 관례이고, 노동경제학의 Mincer 임금 방정식이 대표적인 적용 예이다.

## Part 2. 핵심 개념

### OLS의 두 가지 계산법

- OLS 추정량은 잔차 제곱합을 최소화하고, 1계 조건이 정규방정식이다.

$$
\hat\beta = \arg\min_\beta \|y - X\beta\|^2 \quad\Longrightarrow\quad X'X\hat\beta = X'y
$$

- **정규방정식**: $X'X$를 만들어 직접 푼다. 빠르고 간단하다.

- **QR 분해**: $X = QR$로 분해한다. $Q$는 열이 정규직교인 $n\times p$ 행렬, $R$은 $p\times p$ 상삼각 행렬이다.

$$
X'X\beta = X'y \;\Rightarrow\; R'Q'QR\beta = R'Q'y \;\Rightarrow\; R\beta = Q'y
$$

  $R$이 상삼각이므로 후진대입으로 풀린다.

### 조건수

- 조건수 $\kappa(A) = \sigma_{\max}/\sigma_{\min}$(최대 특이값 ÷ 최소 특이값)은 입력의 작은 오차가 출력에서 얼마나 증폭되는지를 나타낸다.

$$
\text{해의 상대오차} \;\lesssim\; \kappa \times \varepsilon_{\text{mach}},\qquad \varepsilon_{\text{mach}} \approx 2.2\times 10^{-16}
$$

- 핵심은 $\kappa(X'X) = \kappa(X)^2$이라는 점이다. $\kappa(X) = 10^8$이면 QR은 소수점 아래 8자리 정도를 지키지만, 정규방정식은 $\kappa = 10^{16}$이 되어 유효숫자가 하나도 남지 않을 수 있다.

- $\kappa(X)$는 다중공선성이 있을 때, 그리고 변수들의 단위가 크게 다를 때(예: 원 단위 연소득과 나이) 커진다.

### 고전적 추론

- 오차가 동분산이라고 가정하면 분산과 검정통계량은 다음과 같다.

$$
\hat\sigma^2 = \frac{e'e}{n-p},\qquad \widehat{\mathrm{Var}}(\hat\beta) = \hat\sigma^2 (X'X)^{-1},\qquad t_j = \frac{\hat\beta_j}{\mathrm{SE}_j},\qquad R^2 = 1 - \frac{\sum e_i^2}{\sum (y_i-\bar y)^2}
$$

### 이분산-강건 표준오차

- $\mathrm{Var}(u_i \mid x_i) = \sigma_i^2$가 관측치마다 다르면 위 공식은 틀린다. 일반적인 분산은 빵–고기–빵 형태의 샌드위치이다.

$$
\mathrm{Var}(\hat\beta) = (X'X)^{-1}\left(\sum_i \sigma_i^2 x_i x_i'\right)(X'X)^{-1}
$$

- White(1980)는 모르는 $\sigma_i^2$ 자리에 잔차 제곱 $e_i^2$를 넣어도 일치추정량이 된다는 것을 보였다.

| 종류 | 가운데 부분 | 비고 |
|---|---|---|
| HC0 | $\sum e_i^2 x_i x_i'$ | White 원본 |
| HC1 | HC0 × $\frac{n}{n-p}$ | Stata `, robust`의 기본값 |
| HC2, HC3 | 레버리지 $h_{ii}$로 보정 | 소표본에서 더 정확하다 |

### Mincer 임금 방정식

$$
\log(\text{wage}) = \beta_0 + \beta_1\,\text{educ} + \beta_2\,\text{exper} + \beta_3\,\text{exper}^2 + u
$$

- $\beta_1$은 교육 1년의 수익률(대략 8%)로 해석하고, $\text{exper}^2$ 항은 경력의 수익이 점점 줄어든다는 것을 나타낸다.

- 고학력층과 경력이 긴 층의 임금 분산이 더 커서, 실제 데이터에는 이분산이 거의 항상 있다.

### 핵심 가정

- 오차의 조건부 평균이 0이다($E[u \mid X] = 0$). 이 가정이 깨지는 경우(내생성)는 09장에서 다룬다.

- $X$가 완전한 다중공선성 없이 full column rank를 가진다.

- 강건 표준오차는 관측치 사이의 독립을 가정한다. 군집 내 상관이 있으면 군집 강건 표준오차가 필요하다.

### 장점

- QR 분해는 조건수를 제곱하지 않으므로 정규방정식보다 수치적으로 안정적이다.

- 샌드위치 추정량은 이분산의 형태를 몰라도 쓸 수 있고, 동분산일 때도 손해가 크지 않다.

## Part 3. 예제

### 코드에 앞서

- 교육 연수와 경력으로 로그 임금을 설명하는 데이터를 시뮬레이션한다. 오차는 경력이 길수록 커지도록(이분산) 만들었다.

- 참값은 교육 0.08, 경력 0.04, 경력 제곱 −0.0007이다.

### 주의 사항

- 샌드위치의 가운데 부분을 `X' * Diagonal(e.^2) * X`로 쓰면 $n \times n$ 대각행렬을 만들게 된다. 여기서는 `X' * (X .* e.^2)`처럼 브로드캐스팅으로 계산해 큰 행렬을 피했다.

### 1) 정규방정식, QR, 백슬래시

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(11)
n = 2_000
educ  = rand(rng, 9:20, n) .+ 0.0
exper = rand(rng, n) .* 30
ε = randn(rng, n) .* (0.2 .+ 0.02 .* exper)          # 경력이 길수록 오차가 커지는 이분산
logw = 1.0 .+ 0.08 .* educ .+ 0.04 .* exper .- 0.0007 .* exper.^2 .+ ε
X = hcat(ones(n), educ, exper, exper.^2)
y = logw
b_normal = (X'X) \ (X'y)
F = qr(X); b_qr = F.R \ (Matrix(F.Q)' * y)
b_bs = X \ y
println("정규방정식: ", round.(b_normal; digits=5))
println("QR        : ", round.(b_qr; digits=5))
println("X \\ y     : ", round.(b_bs; digits=5))
```

```
정규방정식: [0.91842, 0.08529, 0.04227, -0.00079]
QR        : [0.91842, 0.08529, 0.04227, -0.00079]
X \ y     : [0.91842, 0.08529, 0.04227, -0.00079]
```

- 세 방법이 모두 같은 계수를 준다. 이 데이터처럼 조건이 좋으면 어느 방법이든 괜찮다.

- Julia의 `X \ y`는 직사각 행렬에 대해 내부적으로 QR 분해를 쓴다.

### 2) 조건수

```julia
Xbad = hcat(ones(n), educ .* 1e6, exper, exper.^2)
@printf("cond(X) = %.1e, cond(X'X) = %.1e, cond(Xbad'Xbad) = %.1e\n", cond(X), cond(X'X), cond(Xbad'Xbad))
```

```
cond(X) = 2.1e+03, cond(X'X) = 4.4e+06, cond(Xbad'Xbad) = 5.8e+15
```

- $X'X$의 조건수가 $X$의 조건수의 제곱임을 확인할 수 있다.

- 교육 변수의 단위를 $10^6$배 키우자 $X'X$의 조건수가 $10^{15}$을 넘었다. 배정밀도의 유효숫자를 거의 다 잃는 수준이라, 이때는 정규방정식 대신 QR을 써야 한다.

### 3) 고전적 표준오차와 HC0/HC1

```julia
k = size(X, 2); e = y - X*b_bs
XtXi = inv(X'X)
se_classic = sqrt.(diag(sum(abs2, e)/(n - k) .* XtXi))
meat = X' * (X .* e.^2)
V_hc0 = XtXi * meat * XtXi
se_hc0 = sqrt.(diag(V_hc0)); se_hc1 = se_hc0 .* sqrt(n/(n - k))
println("계수      SE(고전)  SE(HC0)  SE(HC1)")
for (j, nm) in enumerate(["상수", "교육", "경력", "경력²"])
    @printf("%-6s %9.5f %9.5f %9.5f\n", nm, se_classic[j], se_hc0[j], se_hc1[j])
end
```

```
계수      SE(고전)  SE(HC0)  SE(HC1)
상수     0.06047   0.05524   0.05530
교육     0.00341   0.00339   0.00339
경력     0.00542   0.00493   0.00494
경력²    0.00017   0.00019   0.00019
```

- 오차가 경력에 따라 커지므로 경력 관련 계수에서 고전적 표준오차와 HC0/HC1이 다르다.

- 교육 계수는 이분산과 관련이 적어 세 표준오차가 거의 같다.

### 4) 수익률 해석

```julia
@printf("교육 1년의 임금 효과: %.2f%%,  경력 수익이 최대가 되는 시점: %.1f년\n", 100*(exp(b_bs[2]) - 1), -b_bs[3]/(2b_bs[4]))
```

```
교육 1년의 임금 효과: 8.90%,  경력 수익이 최대가 되는 시점: 26.6년
```

- 로그 임금 모형에서 교육 1년의 임금 효과는 $e^{\hat\beta_1} - 1 \approx 8.9\%$이다.

- 경력의 수익은 $-\hat\beta_2 / (2\hat\beta_3) \approx 26.6$년에서 최대가 되고, 그 뒤로는 줄어든다.

---

이전 장 ← [02. 몬테카를로 적분](../02_monte_carlo/) · 다음 장 → [04. 최대우도추정과 뉴턴–랩슨](../04_mle_newton/)
