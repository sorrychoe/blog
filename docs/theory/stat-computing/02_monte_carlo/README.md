# 02. 몬테카를로 적분과 분산 감소 기법

> 기댓값은 결국 적분이고, 적분은 **평균**으로 근사할 수 있다.
> 이 단순한 아이디어가 베이지안 계산, 금융공학, 시뮬레이션 기반 추론(SMM, indirect inference)까지 이어진다.
> 이번 장에서는 몬테카를로 추정량을 만들고, 같은 계산량으로 **더 정확하게** 만드는 요령 세 가지를 익힌다.

## 🎯 이 장에서 배우는 것

- 몬테카를로 추정량과 그 **표준오차**
- 분산 감소 기법 세 가지: **대조변수법(antithetic)**, **통제변수법(control variates)**, **중요도 표집(importance sampling)**
- 🚀 Black–Scholes 옵션 가격을 시뮬레이션으로 구하고 닫힌 해와 비교하기

---

## 📖 개념 정리

### 1. 몬테카를로 추정의 기본

$$
\theta = E[h(X)] = \int h(x) f(x)\,dx \quad\approx\quad \hat\theta_n = \frac1n\sum_{i=1}^n h(X_i),\quad X_i \overset{iid}{\sim} f
$$

- 대수의 법칙 → $\hat\theta_n \to \theta$
- 중심극한정리 → $\hat\theta_n \approx N\!\left(\theta, \sigma^2/n\right)$, 그래서 $\text{SE} = \hat\sigma/\sqrt n$

정확도는 $1/\sqrt n$의 속도로 좋아진다. **소수점 한 자리 더 정확하게 하려면 표본을 100배** 늘려야 한다 😱
그래서 $n$을 늘리는 대신 **$\sigma^2$를 줄이는 기법**이 중요하다.

> 💬 차원이 높아져도 수렴 속도 $1/\sqrt n$이 변하지 않는다는 게 몬테카를로의 진짜 강점이다. 격자 기반 수치적분은 차원이 늘면 계산량이 지수적으로 폭발하기 때문이다.

### 2. 대조변수법 (Antithetic Variates)

$U$와 $1-U$는 둘 다 $U(0,1)$이지만 **완벽한 음의 상관**을 가진다. $h$가 단조함수라면 $h(U)$와 $h(1-U)$도 음의 상관을 가지므로

$$
\mathrm{Var}\!\left(\frac{h(U)+h(1-U)}{2}\right) = \frac{\sigma^2}{2}(1+\rho), \quad \rho<0
$$

이 돼서, 독립 표본 2개를 평균낼 때($\sigma^2/2$)보다 분산이 작아진다. 정규분포라면 $Z$와 $-Z$를 짝지으면 된다.

### 3. 통제변수법 (Control Variates)

기댓값을 **이미 아는** 변수 $C$가 $Y$와 상관되어 있다면

$$
Y_c = Y - c\,(C - E[C]),\qquad c^* = \frac{\mathrm{Cov}(Y,C)}{\mathrm{Var}(C)},\qquad \mathrm{Var}(Y_{c^*}) = (1-\rho^2_{YC})\,\mathrm{Var}(Y)
$$

어디서 본 식 같지 않나요? $c^*$는 **$Y$를 $C$에 회귀한 OLS 기울기**이다. 통제변수법은 "설명 가능한 변동을 회귀로 걷어내는 것"이라고 생각하면 된다.

### 4. 중요도 표집 (Importance Sampling)

$f$ 대신 다른 분포 $g$에서 뽑고 **가중치로 보정**한다.

$$
E_f[h(X)] = \int h(x)\frac{f(x)}{g(x)}g(x)\,dx = E_g\!\left[h(X)\,w(X)\right],\quad w(x) = \frac{f(x)}{g(x)}
$$

희귀 사건 확률(예: $P(Z>4) \approx 3\times10^{-5}$)을 구할 때 특히 강력하다. 평범하게 뽑으면 사건이 거의 안 일어나니까, **사건이 자주 일어나는 곳으로 $g$를 옮기고** 가중치로 되돌리는 것이다.

⚠️ $g$의 꼬리가 $f$보다 얇으면 가중치 분산이 무한대가 될 수 있다. "$g$는 $f$보다 꼬리가 두꺼워야 한다"를 기억하자.

### 5. 🚀 Black–Scholes 옵션 가격

위험중립 측도에서 주가는 기하 브라운 운동을 따르고, 만기 $T$의 주가는

$$
S_T = S_0 \exp\!\left((r - \tfrac{\sigma^2}{2})T + \sigma\sqrt T Z\right),\quad Z\sim N(0,1)
$$

유럽형 콜옵션의 가격은 $e^{-rT}E[\max(S_T-K, 0)]$이다. 닫힌 해가 있어서 시뮬레이션 결과가 맞는지 바로 확인할 수 있다. 아시안 옵션처럼 닫힌 해가 없는 상품에서는 이 방법이 사실상 표준이다.

> 🔢 **수치해석 포인트**: 이 장은 "수치적분의 확률적 버전"이라 주제 자체가 수치계산이지만, 별도의 수치해석 알고리즘은 넣지 않았다.

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, Printf
rng = Xoshiro(7)
n = 10_000
# ---- 1) 기본 몬테카를로: θ = E[e^U] = e − 1
u = rand(rng, n)
plain = exp.(u)
@printf("기본 MC: %.5f ± %.5f (참값 %.5f)\n", mean(plain), std(plain)/sqrt(n), ℯ - 1)
# ---- 2) 대조변수: U와 1−U를 짝지어 평균
u2 = rand(rng, n ÷ 2)
anti = (exp.(u2) .+ exp.(1 .- u2)) ./ 2
@printf("대조변수: %.5f ± %.5f\n", mean(anti), std(anti)/sqrt(n ÷ 2))
# ---- 3) 통제변수: C = U (E[C] = 1/2 를 안다)
c = cov(plain, u) / var(u)
cv = plain .- c .* (u .- 0.5)
@printf("통제변수: %.5f ± %.5f (c* = %.3f, 분산 감소 %.1f%%)\n", mean(cv), std(cv)/sqrt(n), c, 100 * (1 - var(cv)/var(plain)))
# ---- 4) 중요도 표집: P(Z > 4)
z = randn(rng, n)
@printf("그냥 표집: P(Z>4) ≈ %.2e (적중 %d번)\n", mean(z .> 4), sum(z .> 4))
y = randn(rng, n) .+ 4                         # 제안분포 N(4, 1)
w = exp.(-4 .* y .+ 8)                         # φ(y) / φ(y − 4)
isest = (y .> 4) .* w
@printf("중요도 표집: P(Z>4) ≈ %.3e ± %.1e (참값 3.167e-05)\n", mean(isest), std(isest)/sqrt(n))
# ---- 5) Black–Scholes 유럽형 콜옵션
S0, K, r, σ, T = 100.0, 105.0, 0.03, 0.2, 1.0
Φ(x) = 0.5 * (1 + erf_approx(x / sqrt(2)))
function erf_approx(x)          # Abramowitz–Stegun 7.1.26 (오차 < 1.5e-7)
    t = 1 / (1 + 0.3275911 * abs(x))
    y = 1 - (((((1.061405429t - 1.453152027)t) + 1.421413741)t - 0.284496736)t + 0.254829592)t * exp(-x^2)
    sign(x) * y
end
d1 = (log(S0/K) + (r + σ^2/2)T) / (σ*sqrt(T)); d2 = d1 - σ*sqrt(T)
bs = S0*Φ(d1) - K*exp(-r*T)*Φ(d2)
Z = randn(rng, 200_000)
ST = S0 .* exp.((r - σ^2/2)T .+ σ*sqrt(T) .* Z)
pay = exp(-r*T) .* max.(ST .- K, 0)
@printf("콜옵션: 공식 %.4f, MC %.4f ± %.4f\n", bs, mean(pay), std(pay)/sqrt(length(pay)))
```

실행 결과:

```
기본 MC: 1.71567 ± 0.00491 (참값 1.71828)
대조변수: 1.71818 ± 0.00089
통제변수: 1.71813 ± 0.00062 (c* = 1.689, 분산 감소 98.4%)
그냥 표집: P(Z>4) ≈ 0.00e+00 (적중 0번)
중요도 표집: P(Z>4) ≈ 3.116e-05 ± 6.6e-07 (참값 3.167e-05)
콜옵션: 공식 7.1281, MC 7.1372 ± 0.0282
```

- 같은 표본 수에서 대조변수는 표준오차를 약 5배, 통제변수는 약 8배 줄였다. 통제변수는 분산을 98% 줄였다.
- $P(Z>4)$처럼 드문 사건은 그냥 표집하면 1만 번 중 한 번도 나오지 않는다. 사건이 자주 일어나는 분포 $N(4,1)$에서 뽑고 가중치로 보정하는 중요도 표집은 참값에 가까운 추정치를 준다.
- Black–Scholes 콜옵션 가격의 몬테카를로 추정치(7.137 ± 0.028)가 닫힌 공식(7.128)을 표준오차 안에서 맞힌다.

---

이전 장 ← [01. 난수 생성](../01_random_variate_generation/) · 다음 장 → [03. OLS와 선형대수](../03_ols_linear_algebra/)
