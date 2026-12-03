# 10. 정규화 회귀

## Part 1. 방법론 배경

### 개요

- 정규화 회귀는 계수의 크기에 벌점을 주어 계수를 0 쪽으로 끌어당긴다. 약간의 편향을 감수하는 대신 분산을 크게 줄여, 변수가 많을 때 예측 성능을 높인다.

- 이 장에서는 Ridge와 Lasso를 다룬다. Ridge는 닫힌 해로, Lasso는 좌표하강법으로 직접 풀고, KKT 조건으로 해를 검증하고, 교차검증으로 벌점의 크기 $\lambda$를 고른다.

### 정규화 이전에는

#### 1. OLS
- 불편추정량이지만 변수 수 $p$가 표본 수 $n$에 가까워지면 분산이 폭발한다. $p > n$이면 해가 하나로 정해지지도 않는다.

#### 2. 부분집합 선택
- 최적 부분집합 선택이나 단계적 선택으로 변수를 골랐다. 변수 조합의 수가 $2^p$라 계산이 어렵고, 변수가 들어가고 빠지는 것이 이산적이어서 결과가 불안정하다.

### Ridge와 Lasso의 등장

- Hoerl, A. E., & Kennard, R. W.(1970)의 논문 *"Ridge Regression: Biased Estimation for Nonorthogonal Problems"* 에서 Ridge 회귀가 제안되었다.

- Tibshirani, R.(1996)의 논문 *"Regression Shrinkage and Selection via the Lasso"* 에서 $L_1$ 벌점으로 수축과 변수 선택을 동시에 하는 Lasso가 제안되었다.

- Friedman, J., Hastie, T., & Tibshirani, R.(2010)의 논문 *"Regularization Paths for Generalized Linear Models via Coordinate Descent"* 에서 좌표하강법과 warm start로 $\lambda$ 경로 전체를 빠르게 계산하는 방법이 정리되었다. R의 glmnet 패키지가 이 방법을 구현한다.

### 활용 분야

- 고차원 예측 모형, 유전체 데이터 분석, 텍스트 회귀, 그리고 Double/Debiased ML과 post-Lasso 같은 고차원 계량경제학의 출발점으로 쓰인다.

## Part 2. 핵심 개념

### 편향–분산 트레이드오프

$$
E[(y_0 - \hat f(x_0))^2] = \underbrace{\sigma^2}_{\text{줄일 수 없음}} + \underbrace{\text{Bias}^2}_{\text{정규화하면 증가}} + \underbrace{\text{Var}}_{\text{정규화하면 크게 감소}}
$$

- OLS는 편향이 없지만 $p/n$이 크면 분산이 커진다. 정규화는 편향을 조금 늘리고 분산을 크게 줄이는 거래이다.

### Ridge와 Lasso

- 이 장은 glmnet과 같은 규약을 쓴다. $X$는 표준화하고 $y$는 중심화하며, 절편은 두지 않는다.

| | 목적함수 | 해 |
|---|---|---|
| Ridge | $\frac{1}{2n}\|y - X\beta\|^2 + \frac{\lambda}{2}\|\beta\|_2^2$ | $(X'X/n + \lambda I)^{-1}X'y/n$ (닫힌 해) |
| Lasso | $\frac{1}{2n}\|y - X\beta\|^2 + \lambda\|\beta\|_1$ | 닫힌 해 없음 → 좌표하강법 |

- 벌점이 계수의 크기에 매겨지는데, 계수의 크기는 변수의 단위에 따라 달라진다. 그래서 변수를 먼저 표준화한다.

- **Lasso만 계수를 0으로 만드는 이유**: 벌점 문제는 $\|\beta\| \le t$ 영역 안에서 잔차 제곱합을 최소화하는 문제와 같다. Ridge의 제약 영역은 원이라 매끄러워서, 잔차 제곱합의 타원 등고선과 축 위에서 만나는 일이 거의 없다. Lasso의 제약 영역은 마름모라 꼭짓점이 축 위에 있고, 타원이 꼭짓점에 먼저 닿기 쉽다. 꼭짓점에서는 한 계수가 정확히 0이다.

### Soft thresholding

- 변수가 하나뿐이거나 설계가 직교($X'X/n = I$)이면 Lasso 해는 닫힌 형태이다.

$$
\hat\beta_j = S\!\left(\tfrac1n x_j'y,\;\lambda\right),\qquad S(z,\gamma) = \text{sign}(z)\,(|z| - \gamma)_+
$$

- $|z| \le \gamma$인 구간에서는 해가 정확히 0이 된다. 이것이 Lasso의 변수 선택이다.

```
 S(z, γ)
    │        ╱
    │       ╱
 ───┼──━━━━╱───── z     ← [-γ, γ] 구간은 정확히 0
   ╱━━━━━━
  ╱ │
```

### 좌표하강법

- 다변수 문제를 한 번에 하나의 좌표만 최적화하며 반복해서 푼다. 다른 $\beta_k$를 고정하면 $\beta_j$에 대한 문제는 위의 1변수 문제가 된다.

$$
\rho_j = \frac1n x_j'(y - X\beta + x_j\beta_j) = \frac1n x_j'r + \beta_j,\qquad \beta_j \leftarrow S(\rho_j, \lambda)
$$

- **잔차 갱신**: $\beta_j$가 $\delta$만큼 바뀌면 $r \leftarrow r - \delta\,x_j$로 갱신한다. 매번 $y - X\beta$를 새로 계산하는 $O(np)$ 대신 $O(n)$이면 된다.

- **수렴**: 목적함수가 볼록이고 미분 불가능한 부분 $\|\beta\|_1$이 좌표별로 분리되므로 좌표하강법의 수렴이 보장된다. Tseng, P.(2001)의 논문 *"Convergence of a Block Coordinate Descent Method for Nondifferentiable Minimization"* 에서 증명되었다.

- **warm start**: $\lambda$를 큰 값부터 조금씩 줄이면서 직전 해를 다음 시작점으로 쓰면, 각 $\lambda$에서 몇 바퀴 만에 수렴한다.

- $\lambda \ge \lambda_{\max} = \max_j |x_j'y|/n$이면 $\hat\beta = 0$이다. 그래서 경로는 보통 $\lambda_{\max}$에서 $0.001\lambda_{\max}$까지 로그 등간격으로 잡는다.

### KKT 조건

- Lasso 해 $\hat\beta$는 다음을 만족해야 한다. 여기서 $g_j = \frac1n x_j'(y - X\hat\beta)$이다.

$$
\begin{cases} g_j = \lambda\,\text{sign}(\hat\beta_j) & \hat\beta_j \ne 0 \\ |g_j| \le \lambda & \hat\beta_j = 0 \end{cases}
$$

- 선택된 변수는 잔차와의 상관이 정확히 $\pm\lambda$이고, 선택되지 않은 변수는 $\lambda$ 이하라는 뜻이다. 정답을 주는 패키지 없이도 해를 검증할 수 있다.

### 교차검증으로 λ 고르기

```
데이터를 K조각으로:  [1][2][3][4][5]
k=1:  검증=[1]  훈련=[2][3][4][5]  → 각 λ의 MSE
k=2:  검증=[2]  훈련=[1][3][4][5]  → 각 λ의 MSE
...
CV(λ) = 평균 MSE → 최소인 λ 선택
```

- 검증 데이터를 변환할 때는 훈련 데이터의 평균과 표준편차를 써야 한다. 검증 데이터의 통계량을 쓰면 정보가 새어 나간다(data leakage).

### 핵심 가정

- 참 모형이 희소하다(소수의 변수만 효과가 있다)고 가정할 때 Lasso가 잘 작동한다. 효과가 많은 변수에 고르게 퍼져 있으면 Ridge가 더 낫다.

- 서로 강하게 상관된 변수들이 있으면 Lasso는 그중 하나만 임의로 고르는 경향이 있다. 이때는 Elastic Net이 대안이다.

### 장점

- Ridge는 다중공선성이 심하거나 $p > n$이어도 안정적인 해를 준다.

- Lasso는 수축과 변수 선택을 한 번에 해서 해석하기 쉬운 희소 모형을 만든다.

## Part 3. 예제

### 코드에 앞서

- 표본 100개, 변수 50개인 데이터를 만든다. 50개 중 처음 5개만 실제 효과 $(3, -2, 1.5, 1, -1)$가 있고 나머지는 0이다.

- OLS, Ridge, Lasso의 추정 오차 $\|\hat\beta - \beta\|$를 비교하고, Lasso 해를 KKT 조건으로 검증한 뒤, 5겹 교차검증으로 $\lambda$를 고른다.

### 주의 사항

- 예제의 `ridge` 함수는 $(X'X + \lambda I)^{-1}X'y$로 계산했다. 위 표의 정의와 비교하면 $\lambda$의 척도가 $n$배 다르다.

- 간단히 하려고 표준화는 전체 데이터로 한 번만 했다. 실무에서는 교차검증의 각 조각마다 훈련 데이터로 표준화해야 한다.

### 1) Ridge와 Lasso

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(12)
n, p = 100, 50
X = randn(rng, n, p)
X = (X .- mean(X; dims=1)) ./ std(X; dims=1)        # 표준화
βtrue = zeros(p); βtrue[1:5] = [3.0, -2.0, 1.5, 1.0, -1.0]   # 50개 중 5개만 0이 아님
y = X * βtrue .+ randn(rng, n)
y = y .- mean(y)
ridge(X, y, λ) = (X'X + λ*I) \ (X'y)
soft(z, γ) = sign(z) * max(abs(z) - γ, 0.0)
function lasso_cd(X, y, λ; β = zeros(size(X, 2)), tol = 1e-8, maxit = 10_000)
    n = size(X, 1); r = y - X*β; colsq = vec(sum(abs2, X; dims=1)) ./ n
    for it in 1:maxit
        maxδ = 0.0
        for j in eachindex(β)
            old = β[j]
            ρ = dot(view(X, :, j), r) / n + colsq[j] * old
            β[j] = soft(ρ, λ) / colsq[j]
            δ = β[j] - old
            if δ != 0
                r .-= δ .* view(X, :, j); maxδ = max(maxδ, abs(δ))
            end
        end
        maxδ < tol && return β, it
    end
    β, maxit
end
ols = X \ y
br = ridge(X, y, 10.0)
bl, it = lasso_cd(X, y, 0.1)
err(b) = norm(b - βtrue)
@printf("추정 오차 ‖β̂−β‖: OLS %.3f, Ridge(λ=10) %.3f, Lasso(λ=0.1) %.3f\n", err(ols), err(br), err(bl))
@printf("Lasso: %d번 반복, 0이 아닌 계수 %d개, 처음 5개 %s\n", it, count(!=(0), bl), string(round.(bl[1:5]; digits=2)))
```

```
추정 오차 ‖β̂−β‖: OLS 0.999, Ridge(λ=10) 1.109, Lasso(λ=0.1) 0.437
Lasso: 16번 반복, 0이 아닌 계수 15개, 처음 5개 [2.91, -1.94, 1.41, 0.81, -0.9]
```

- 50개 중 5개만 실제 신호인 희소한 상황에서 Lasso의 추정 오차가 가장 작다. Ridge는 모든 계수를 조금씩 줄일 뿐 0으로 만들지 않는다.

- 좌표하강법은 16번 만에 수렴했다. 실제 신호 5개를 모두 찾았고, 크기는 참값보다 조금 작다(수축).

### 2) KKT 조건으로 해 검증

```julia
g = X' * (y - X*bl) ./ n
@printf("KKT: 0인 계수의 max|grad| = %.4f (≤ λ = 0.1), 0이 아닌 계수의 max| |grad| − λ | = %.1e\n",
        maximum(abs.(g[bl .== 0])), maximum(abs.(abs.(g[bl .!= 0]) .- 0.1)))
```

```
KKT: 0인 계수의 max|grad| = 0.0917 (≤ λ = 0.1), 0이 아닌 계수의 max| |grad| − λ | = 1.2e-09
```

- 0인 계수의 기울기 절댓값은 모두 $\lambda$ 이하이고, 0이 아닌 계수의 기울기 절댓값은 $10^{-9}$ 오차 안에서 정확히 $\lambda$이다. 구한 해가 최적해이다.

### 3) 5겹 교차검증으로 λ 고르기

```julia
λs = exp.(range(log(1.0), log(0.005); length = 30))
folds = shuffle(rng, repeat(1:5, n ÷ 5))
cv = zeros(length(λs))
for k in 1:5
    tr, te = folds .!= k, folds .== k
    β = zeros(p)
    for (i, λ) in enumerate(λs)
        β, _ = lasso_cd(X[tr, :], y[tr], λ; β = β)        # 직전 λ의 해에서 출발
        cv[i] += mean(abs2, y[te] - X[te, :] * β) / 5
    end
end
λbest = λs[argmin(cv)]
bb, _ = lasso_cd(X, y, λbest)
@printf("CV로 고른 λ = %.4f, 0이 아닌 계수 %d개, 참 신호 5개 중 %d개 선택\n", λbest, count(!=(0), bb), count(!=(0), bb[1:5]))
```

```
CV로 고른 λ = 0.0775, 0이 아닌 계수 18개, 참 신호 5개 중 5개 선택
```

- 교차검증으로 고른 $\lambda$는 참 신호 5개를 모두 포함하지만 잡음 변수도 일부 함께 고른다.

- 예측 오차를 최소화하는 $\lambda$는 변수 선택에는 관대한 편이다. 더 희소한 모형이 필요하면 최소 오차에서 표준오차 1개 이내의 가장 큰 $\lambda$를 고르는 1-SE 규칙을 쓴다.

---

이전 장 ← [09. 도구변수와 GMM](../09_iv_gmm/)
