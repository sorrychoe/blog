# 10. 정규화 회귀: Ridge와 Lasso (좌표하강법)

> 변수가 50개, 표본이 100개. OLS는 계산은 되지만 잡음까지 열심히 맞추느라 새 데이터에서는 엉망이 된다.
> **"계수를 일부러 0 쪽으로 끌어당기면"** 약간의 편향을 감수하는 대신 분산이 크게 준다.
> 머신러닝과 고차원 계량경제학(Double/Debiased ML, post-Lasso 등)의 출발점이 되는 장이다.

## 🎯 이 장에서 배우는 것

- Ridge: 닫힌 해와 수축(shrinkage)의 의미
- Lasso: 왜 계수가 **정확히 0**이 되는가 (soft thresholding)
- 🔢 **좌표하강법**과 잔차 갱신 트릭
- 🔢 **λ 경로**와 warm start
- 볼록 최적화의 **KKT 조건**으로 해를 검증하기
- **K-겹 교차검증**으로 λ 고르기
- 🚀 희소 신호 복원: OLS vs Ridge vs Lasso

---

## 📖 개념 정리

### 1. 편향–분산 트레이드오프, 다시

$$
E[(y_0 - \hat f(x_0))^2] = \underbrace{\sigma^2}_{\text{줄일 수 없음}} + \underbrace{\text{Bias}^2}_{\text{정규화하면 }\uparrow} + \underbrace{\text{Var}}_{\text{정규화하면 }\downarrow\downarrow}
$$

OLS는 불편추정량이지만, $p/n$이 크면 분산이 폭발한다. 정규화는 편향을 조금 주고 분산을 크게 줄이는 거래이다.

### 2. Ridge와 Lasso

이 장은 glmnet과 같은 규약을 쓴다. ($X$는 표준화, $y$는 중심화, 절편 없음)

| | 목적함수 | 해 |
|---|---|---|
| **Ridge** | $\frac{1}{2n}\|y - X\beta\|^2 + \frac{\lambda}{2}\|\beta\|_2^2$ | $(X'X/n + \lambda I)^{-1}X'y/n$ (닫힌 해) |
| **Lasso** | $\frac{1}{2n}\|y - X\beta\|^2 + \lambda\|\beta\|_1$ | 닫힌 해 없음 → **좌표하강법** |

**왜 표준화할까?** 벌점이 계수의 크기에 매겨지는데, 변수의 단위(원 vs 만원)에 따라 계수의 크기가 달라지기 때문이다.

**기하학적 직관: 왜 Lasso만 0을 만들까?**

벌점 문제는 "$\|\beta\| \le t$라는 영역 안에서 RSS를 최소화"하는 문제와 같다. 2차원에서 그려 보면

- Ridge의 제약 영역 $\beta_1^2 + \beta_2^2 \le t$는 **원**이다. 매끄러워서 RSS의 타원 등고선과 축 위에서 만날 일이 거의 없다. 그래서 계수가 작아지기만 하고 0이 되지는 않는다.
- Lasso의 제약 영역 $|\beta_1| + |\beta_2| \le t$는 **마름모**이다. 뾰족한 꼭짓점이 축 위에 있어서 타원이 꼭짓점에 먼저 닿기 쉽다. 꼭짓점에서는 한 계수가 **정확히 0**이다.

차원이 높아질수록 꼭짓점과 모서리가 많아져서 이 효과가 더 강해진다.

### 3. Soft Thresholding

변수가 하나뿐(또는 설계가 직교 $X'X/n = I$)이면 Lasso 해는 닫힌 형태이다.

$$
\hat\beta_j = S\!\left(\tfrac1n x_j'y,\;\lambda\right),\qquad S(z,\gamma) = \text{sign}(z)\,(|z| - \gamma)_+
$$

```
 S(z, γ)
    │        ╱
    │       ╱
 ───┼──━━━━╱───── z     ← [-γ, γ] 구간은 정확히 0 (이게 변수 선택!)
   ╱━━━━━━
  ╱ │
```

### 4. 🔢 수치해석 포인트: 좌표하강법

다변수 문제를 **한 번에 하나의 좌표만** 최적화하는 걸 반복해서 푼다. 다른 $\beta_k$를 고정하면 $\beta_j$에 대한 문제는 위의 1변수 문제가 되니까

$$
\rho_j = \frac1n x_j'\underbrace{(y - X\beta + x_j\beta_j)}_{\text{부분잔차}} = \frac1n x_j'r + \beta_j,\qquad \beta_j \leftarrow S(\rho_j, \lambda)
$$

- **잔차 갱신 트릭**: $\beta_j$가 $\delta$만큼 변하면 $r \leftarrow r - \delta\,x_j$. 매번 $y - X\beta$를 새로 계산하는 것($O(np)$)보다 훨씬 싸요($O(n)$).
- **왜 수렴할까?** 목적함수가 볼록이고, 미분 불가능한 부분 $\|\beta\|_1$이 좌표별로 분리된다 → 좌표하강법의 수렴이 보장된다 (Tseng, 2001).
- **Warm start**: $\lambda$를 큰 값부터 조금씩 줄이면서, 직전 해를 다음 시작점으로 쓰면 각 $\lambda$에서 몇 바퀴 만에 수렴한다.
- $\lambda_{\max} = \max_j |x_j'y|/n$ 이상이면 $\hat\beta = 0$이라서, 경로는 보통 $\lambda_{\max}$에서 $0.001\lambda_{\max}$까지 로그 등간격으로 잡는다.

### 5. KKT 조건: 내 해가 맞는지 확인하는 법

Lasso 해 $\hat\beta$는 다음을 만족해야 한다 ($g_j = \frac1n x_j'(y - X\hat\beta)$).

$$
\begin{cases} g_j = \lambda\,\text{sign}(\hat\beta_j) & \hat\beta_j \ne 0 \\ |g_j| \le \lambda & \hat\beta_j = 0 \end{cases}
$$

"선택된 변수는 잔차와의 상관이 정확히 $\pm\lambda$, 선택 안 된 변수는 $\lambda$ 이하"라는 뜻이다. 정답 패키지 없이도 해를 검증할 수 있는 강력한 도구이다.

### 6. 교차검증으로 λ 고르기

```
데이터를 K조각으로:  [1][2][3][4][5]
k=1:  검증=[1]  훈련=[2][3][4][5]  → 각 λ의 MSE
k=2:  검증=[2]  훈련=[1][3][4][5]  → 각 λ의 MSE
...
CV(λ) = 평균 MSE → 최소인 λ 선택
```

⚠️ 테스트 데이터를 변환할 때는 **훈련 데이터의 평균과 표준편차**를 써야 한다. 테스트 데이터의 통계량을 쓰면 정보가 새어 나가요(data leakage).

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(12)
n, p = 100, 50
X = randn(rng, n, p)
X = (X .- mean(X; dims=1)) ./ std(X; dims=1)        # 표준화
βtrue = zeros(p); βtrue[1:5] = [3.0, -2.0, 1.5, 1.0, -1.0]   # 50개 중 5개만 0이 아님
y = X * βtrue .+ randn(rng, n)
y = y .- mean(y)
# ---- 1) Ridge: 닫힌 해
ridge(X, y, λ) = (X'X + λ*I) \ (X'y)
# ---- 2) Lasso: 좌표하강법 + soft thresholding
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
# ---- 3) KKT 조건 확인: |x_j'r/n| ≤ λ (β_j = 0),  x_j'r/n = λ·sign(β_j) (β_j ≠ 0)
g = X' * (y - X*bl) ./ n
@printf("KKT: 0인 계수의 max|grad| = %.4f (≤ λ = 0.1), 0이 아닌 계수의 max| |grad| − λ | = %.1e\n",
        maximum(abs.(g[bl .== 0])), maximum(abs.(abs.(g[bl .!= 0]) .- 0.1)))
# ---- 4) 5겹 교차검증으로 λ 고르기 (warm start)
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

실행 결과:

```
추정 오차 ‖β̂−β‖: OLS 0.999, Ridge(λ=10) 1.109, Lasso(λ=0.1) 0.437
Lasso: 16번 반복, 0이 아닌 계수 15개, 처음 5개 [2.91, -1.94, 1.41, 0.81, -0.9]
KKT: 0인 계수의 max|grad| = 0.0917 (≤ λ = 0.1), 0이 아닌 계수의 max| |grad| − λ | = 1.2e-09
CV로 고른 λ = 0.0775, 0이 아닌 계수 18개, 참 신호 5개 중 5개 선택
```

- 변수 50개 중 5개만 실제 신호인 희소한 상황에서 Lasso의 추정 오차가 가장 작다. Ridge는 모든 계수를 조금씩 줄일 뿐 0으로 만들지 않는다.
- 좌표하강법은 16번 만에 수렴했고, 실제 신호 5개를 모두 찾으면서 크기를 조금 줄였다(수축).
- KKT 조건으로 해가 맞는지 확인한다. 0인 계수의 기울기 절댓값은 모두 λ 이하이고, 0이 아닌 계수의 기울기 절댓값은 정확히 λ다.
- 5겹 교차검증으로 고른 λ는 참 신호 5개를 모두 포함한다. 대신 잡음 변수도 일부 함께 고른다. 예측 오차를 최소화하는 λ는 변수 선택에는 다소 관대한 편이다.

---

이전 장 ← [09. 도구변수와 GMM](../09_iv_gmm/) · 🎉 마지막 장이다!
