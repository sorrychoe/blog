# 04. 최대우도추정과 뉴턴–랩슨: 로지스틱 회귀를 직접 적합하기

> `glm(y ~ x, family = binomial)`을 실행하면 출력 맨 아래에 "Number of Fisher Scoring iterations: 4"라는 줄이 나온다.
> 그 네 번의 반복 안에서 무슨 일이 일어나는지 오늘 직접 만들어 본다.
> MLE는 계량경제학과 통계학 거의 모든 모형(프로빗, 포아송, 생존분석, 구조모형)의 공통 엔진이다.

## 🎯 이 장에서 배우는 것

- 로그우도, 스코어, 헤시안(정보행렬)을 유도하고 코딩하기
- 🔢 **뉴턴–랩슨** 최적화와 안전장치(step halving)
- 🔢 **경사상승법(경사하강법)**과 **미니배치 SGD**, 그리고 뉴턴법과의 비교
- 🔢 **수치미분**으로 내가 유도한 그래디언트 검산하기
- 🔢 **오버플로를 피하는** 로그우도 계산 (`log1pexp`)
- MLE 표준오차와 **평균 한계효과(AME)**
- 🚀 대출 부도 확률 모형

---

## 📖 개념 정리

### 1. 로지스틱 회귀 모형

$$
P(y_i = 1 \mid x_i) = p_i = \sigma(x_i'\beta) = \frac{1}{1 + e^{-x_i'\beta}}
$$

로그우도는

$$
\ell(\beta) = \sum_i \left[ y_i\log p_i + (1-y_i)\log(1-p_i) \right] = \sum_i \left[ y_i \eta_i - \log(1 + e^{\eta_i}) \right],\quad \eta_i = x_i'\beta
$$

오른쪽 형태로 정리해 두면 $\log(0)$을 계산할 일이 없어서 안전하다.

### 2. 스코어와 헤시안

미분하면 놀랍도록 깔끔한 식이 나온다 ($\sigma'(\eta) = \sigma(1-\sigma)$를 쓰면 된다).

$$
s(\beta) = \frac{\partial\ell}{\partial\beta} = \sum_i (y_i - p_i)\,x_i = X'(y - p)
$$

$$
H(\beta) = \frac{\partial^2\ell}{\partial\beta\,\partial\beta'} = -\sum_i p_i(1-p_i)\,x_i x_i' = -X'WX
$$

$H$가 항상 음정치라서 $\ell$은 **오목함수**이다. 그러니 국소 최댓값이 곧 전역 최댓값이고, 뉴턴법이 잘 작동한다.

### 3. 🔢 뉴턴–랩슨법

$\ell$을 현재 점 $\beta_t$ 근처에서 2차 테일러 근사하고, 그 근사식의 최댓점으로 이동한다.

$$
\beta_{t+1} = \beta_t - H(\beta_t)^{-1}\,s(\beta_t) = \beta_t + (X'WX)^{-1}X'(y - p)
$$

- **2차 수렴**: 해 근처에서는 매 반복마다 정확한 자릿수가 대략 두 배로 늘어난다. 그래서 5~7번이면 충분하다.
- **안전장치 (step halving)**: 해에서 멀리 떨어진 곳에서는 2차 근사가 부정확해서 오히려 $\ell$이 줄 수 있다. 그럴 땐 step을 $1/2, 1/4, \dots$로 줄여서 $\ell$이 늘어나는 지점을 찾는다. (line search의 가장 단순한 형태이다.)
- **IRLS와의 관계**: 위 업데이트를 정리하면 "가중치 $W$, 작업 반응변수 $z = X\beta + W^{-1}(y-p)$로 하는 가중최소제곱"이 된다. 그래서 반복가중최소제곱(IRLS)이라고도 부른다.

> 시리즈 전체에서 수치해석 비중이 가장 큰 장이다. MLE를 "구현"하려면 최적화를 피할 수 없어서
> 최적화 알고리즘을 이 장에 모아 두었다. 다른 장은 통계 내용 위주로 가볍게 유지한다.

### 4. 🔢 수치적으로 안전한 $\log(1+e^x)$

$x = 1000$이면 `exp(1000) = Inf`라서 `log(1 + exp(1000)) = Inf`가 나온다. 하지만 답은 그냥 1000이다. 그래서

$$
\log(1+e^x) = \begin{cases} x + \log(1 + e^{-x}) & x > 0 \\ \log(1 + e^{x}) & x \le 0 \end{cases}
$$

로 나눠서 계산하고, $\log(1+z)$는 작은 $z$에서도 정확한 `log1p(z)`로 계산한다. 06장의 log-sum-exp도 같은 아이디어이다.

### 5. 🔢 수치미분으로 검산하기

그래디언트를 손으로 유도하다 보면 부호나 전치 실수가 정말 자주 나온다. **중앙차분**

$$
\frac{\partial f}{\partial\beta_j} \approx \frac{f(\beta + h e_j) - f(\beta - h e_j)}{2h}
$$

과 비교해 보는 습관을 들이면 디버깅 시간이 확 준다. $h$가 너무 크면 절단오차($O(h^2)$), 너무 작으면 반올림오차($O(\varepsilon/h)$)가 커지니 $h \approx 10^{-5}$에서 $10^{-6}$ 정도가 적당하다.

### 6. 🔢 경사상승법(경사하강법)과 SGD: 헤시안 없이 올라가기

뉴턴법은 빠르지만 매 반복마다 $p\times p$ 헤시안을 만들고 풀어야 한다. 변수가 수만 개라면 부담스럽다. **경사상승법**은 그래디언트만 쓴다.

$$
\beta_{t+1} = \beta_t + \eta\, \nabla\!\left[\tfrac1n\ell(\beta_t)\right] = \beta_t + \eta\,\frac{X'(y - p_t)}{n}
$$

> 💬 이름 이야기: 손실함수 $-\ell$을 **최소화**하면 경사**하강**법, $\ell$을 **최대화**하면 경사**상승**법이다. 부호만 다를 뿐 같은 알고리즘이다.

| | 뉴턴–랩슨 | 경사상승법 | 미니배치 SGD |
|---|---|---|---|
| 한 번 반복 비용 | $O(np^2 + p^3)$ | $O(np)$ | $O(bp)$, $b$ = 배치 크기 |
| 수렴 속도 | 2차 (매우 빠름) | 1차 (조건수 $\kappa$에 좌우) | 느리지만 데이터가 클수록 유리 |
| 필요한 것 | 헤시안 | 그래디언트, 학습률 $\eta$ | 그래디언트, 학습률 스케줄 |

- **학습률 정하기**: 평균 그래디언트가 $L$-립시츠 연속이면 $\eta = 1/L$에서 매 스텝 목적함수가 반드시 좋아진다. 로지스틱에서는 $p(1-p) \le 1/4$이라서 $L = \lambda_{\max}(X'X)/(4n)$이다.
- **조건수의 저주**: 오차가 대략 매번 $(1 - 1/\kappa)$배씩 준다. 변수 스케일이 제각각이면 $\kappa$가 커져서 몇만 번씩 돌아야 할 수도 있다. 그래서 **표준화**가 중요하다 (03장 조건수 이야기와 같은 뿌리이다).
- **SGD**: 매 스텝 무작위 배치 $b$개의 평균 그래디언트(전체 그래디언트의 불편추정량)를 쓴다. 학습률을 점점 줄여야 해 근처에서 출렁이지 않는다 (Robbins–Monro 조건). 딥러닝 옵티마이저(Adam 등)의 뿌리이다.

### 7. MLE의 표준오차와 한계효과

- 점근분산: $\widehat{\mathrm{Var}}(\hat\beta) = \left[-H(\hat\beta)\right]^{-1} = (X'\hat WX)^{-1}$ (피셔정보의 역행렬)
- 계수 $\beta_j$는 **로그오즈** 단위라서 해석이 어렵다. 그래서 **평균 한계효과(AME)**를 보고하는 게 관례이다.

$$
\text{AME}_j = \frac1n\sum_i \frac{\partial p_i}{\partial x_{ij}} = \frac1n\sum_i p_i(1-p_i)\,\hat\beta_j
$$

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(3)
n = 5_000
income = randn(rng, n); debt = randn(rng, n)
X = hcat(ones(n), income, debt)
βtrue = [-1.0, -0.8, 1.2]
p = 1 ./ (1 .+ exp.(-X*βtrue))
y = Float64.(rand(rng, n) .< p)                 # 부도 여부
log1pexp(x) = x > 0 ? x + log1p(exp(-x)) : log1p(exp(x))
loglik(β) = sum(y .* (X*β) .- log1pexp.(X*β))
score(β) = X' * (y .- 1 ./ (1 .+ exp.(-X*β)))
function hessian(β)
    μ = 1 ./ (1 .+ exp.(-X*β))
    -X' * (X .* (μ .* (1 .- μ)))
end
# ---- 1) 뉴턴–랩슨
β = zeros(3)
for it in 1:20
    step = hessian(β) \ score(β)
    global β = β - step
    @printf("반복 %d: logL = %.4f, |step| = %.2e\n", it, loglik(β), norm(step))
    norm(step) < 1e-10 && break
end
se = sqrt.(diag(inv(-hessian(β))))
println("추정치: ", round.(β; digits=4), "  (참값 ", βtrue, ")")
println("표준오차: ", round.(se; digits=4))
# ---- 2) log1pexp가 필요한 이유
@printf("log(1+exp(800)) 순진하게: %s, log1pexp: %.1f\n", log(1 + exp(800.0)), log1pexp(800.0))
# ---- 3) 수치미분으로 스코어 검산
function numgrad(f, β; h = 1e-6)
    [(f(β .+ h .* (1:length(β) .== j)) - f(β .- h .* (1:length(β) .== j))) / 2h for j in eachindex(β)]
end
β0 = zeros(3)
@printf("해석적 스코어 vs 수치미분 최대 차이: %.2e\n", maximum(abs.(score(β0) .- numgrad(loglik, β0))))
# ---- 4) 경사상승법: 같은 해로 가지만 훨씬 오래 걸린다
βg = zeros(3); iters = 0
while true
    g = score(βg) ./ n
    global βg += 1.0 .* g; global iters += 1
    (norm(g) < 1e-8 || iters > 100_000) && break
end
@printf("경사상승법: %d번 반복, 추정치 %s\n", iters, string(round.(βg; digits=4)))
# ---- 5) 평균 한계효과(AME)
μ = 1 ./ (1 .+ exp.(-X*β))
@printf("소득 1SD 증가의 평균 한계효과: %.4f (부도 확률 %.1f%%p 감소)\n", mean(μ .* (1 .- μ)) * β[2], -100mean(μ .* (1 .- μ)) * β[2])
```

실행 결과:

```
반복 1: logL = -2612.0825, |step| = 1.12e+00
반복 2: logL = -2551.5738, |step| = 4.10e-01
반복 3: logL = -2549.5737, |step| = 9.26e-02
반복 4: logL = -2549.5705, |step| = 3.94e-03
반복 5: logL = -2549.5705, |step| = 6.73e-06
반복 6: logL = -2549.5705, |step| = 1.97e-11
추정치: [-0.8983, -0.7976, 1.1026]  (참값 [-1.0, -0.8, 1.2])
표준오차: [0.0368, 0.0389, 0.0415]
log(1+exp(800)) 순진하게: Inf, log1pexp: 800.0
해석적 스코어 vs 수치미분 최대 차이: 2.99e-07
경사상승법: 182번 반복, 추정치 [-0.8983, -0.7976, 1.1026]
소득 1SD 증가의 평균 한계효과: -0.1353 (부도 확률 13.5%p 감소)
```

- 뉴턴–랩슨은 6번 만에 수렴했다. 반복할 때마다 정확한 자릿수가 대략 두 배로 늘어나는 2차 수렴이 `|step|` 열에 보인다.
- `log(1 + exp(800))`은 `Inf`가 되지만 `log1pexp`는 정확히 800을 돌려준다.
- 해석적으로 구한 스코어와 수치미분의 차이가 $10^{-7}$ 수준이라 도함수 구현이 맞다는 것을 확인할 수 있다.
- 경사상승법도 같은 해에 도달하지만 182번 반복했다. 헤시안을 쓰지 않는 대신 수렴이 느리다.
- 평균 한계효과로 보면 소득이 1 표준편차 높으면 부도 확률이 평균 13.5%p 낮다. 로그 오즈 단위의 계수보다 해석하기 쉽다.

---

이전 장 ← [03. OLS와 선형대수](../03_ols_linear_algebra/) · 다음 장 → [05. 부트스트랩](../05_bootstrap/)
