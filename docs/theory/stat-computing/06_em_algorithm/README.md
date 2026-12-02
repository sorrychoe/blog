# 06. EM 알고리즘: 가우시안 혼합모형 직접 적합하기

> 데이터 안에 보이지 않는 **집단**이 숨어 있다면 어떻게 할까? 예를 들어 소비자 유형, 경기 국면, 잠재 계층 같은 것들이다.
> 각 관측치가 어느 집단에 속하는지 알면 추정은 쉽다. 반대로 모수를 알면 소속을 추측할 수 있다.
> **"추측하고, 추정하고, 다시 추측하기"**를 반복하는 게 EM 알고리즘이다.

## 🎯 이 장에서 배우는 것

- 잠재변수 모형과 완전 데이터 / 불완전 데이터 우도
- EM 알고리즘의 E-step과 M-step
- 🔢 확률을 **로그 공간**에서 다루는 log-sum-exp 트릭
- EM의 단조성(로그우도가 절대 줄지 않음)을 디버깅 도구로 쓰는 법
- 🚀 BIC로 혼합 성분 개수 고르기

---

## 📖 개념 정리

### 1. 가우시안 혼합모형 (GMM)

$$
f(x) = \sum_{k=1}^K w_k\,\varphi(x;\mu_k,\sigma_k),\qquad \sum_k w_k = 1
$$

생성 과정으로 보면 이해하기 쉽다.

1. 잠재변수 $z_i \in \{1,\dots,K\}$를 확률 $w$로 뽑는다 ← **관측할 수 없다**
2. $x_i \mid z_i = k \sim N(\mu_k, \sigma_k^2)$

관측 로그우도 $\ell(\theta) = \sum_i \log \sum_k w_k\varphi(x_i;\mu_k,\sigma_k)$는 **log 안에 합**이 들어 있어서 직접 최대화하기 어렵다.

### 2. EM 알고리즘

만약 $z_i$를 알았다면? 집단별로 평균과 분산을 구하면 끝이다. EM은 이 "만약"을 이용한다.

**E-step** (Expectation): 현재 모수로 각 관측치의 소속 확률(책임도)을 계산한다.

$$
r_{ik} = P(z_i = k \mid x_i, \theta^{(t)}) = \frac{w_k\varphi(x_i;\mu_k,\sigma_k)}{\sum_j w_j\varphi(x_i;\mu_j,\sigma_j)}
$$

**M-step** (Maximization): 책임도를 가중치로 쓴 가중 MLE를 구한다.

$$
N_k = \sum_i r_{ik},\quad w_k = \frac{N_k}{n},\quad \mu_k = \frac{\sum_i r_{ik}x_i}{N_k},\quad \sigma_k^2 = \frac{\sum_i r_{ik}(x_i-\mu_k)^2}{N_k}
$$

**핵심 성질**: 매 반복마다 $\ell(\theta^{(t+1)}) \ge \ell(\theta^{(t)})$가 성립한다. (Jensen 부등식으로 증명한다. 생각해 볼 질문 참고.)

```
  θ⁽⁰⁾ ──E──▶ r⁽⁰⁾ ──M──▶ θ⁽¹⁾ ──E──▶ r⁽¹⁾ ──M──▶ θ⁽²⁾ ...
              │                       │
         "누가 어디 속하나?"         "그럼 모수는?"
```

### 3. 🔢 수치해석 포인트: log-sum-exp

$x_i$가 어떤 성분의 평균에서 멀리 떨어져 있으면 $\varphi(x_i;\mu_k,\sigma_k)$가 $10^{-300}$보다 작아져서 **0으로 사라져요(underflow).** 모든 성분에서 0이 되면 $r_{ik} = 0/0 = \text{NaN}$이다. 그래서 로그 공간에서 계산한다.

$$
\log\sum_j e^{v_j} = m + \log\sum_j e^{v_j - m},\qquad m = \max_j v_j
$$

가장 큰 항이 $e^0 = 1$이 되니 합이 0이 될 수 없고, 넘칠 수도 없다. 이 트릭은 HMM, 베이지안 계산, 소프트맥스, 다항 로짓 등 **확률을 곱하고 더하는 모든 곳**에서 쓰인다.

### 4. EM의 함정들

| 문제 | 증상 | 대처 |
|---|---|---|
| **국소 최댓값** | 초기값에 따라 결과가 다르다 | 여러 초기값으로 돌려서 로그우도가 가장 큰 결과 선택 |
| **특이점** | 한 성분이 데이터 1개에 붙어서 $\sigma_k\to0$, $\ell\to\infty$ | $\sigma$ 하한 설정, 사전분포 추가 |
| **라벨 스위칭** | 성분 1과 2의 이름이 실행마다 바뀜 | $\mu$ 크기순으로 정렬해서 보고 |
| **느린 수렴** | 성분이 많이 겹치면 수백 번 반복 | 가속 기법(SQUAREM 등) |

### 5. 🚀 성분 개수 선택: BIC

$$
\text{BIC} = -2\ell(\hat\theta) + d\log n,\qquad d = 3K - 1\;(\text{혼합비율 } K{-}1 + \text{평균 } K + \text{표준편차 } K)
$$

$K$를 늘리면 $\ell$은 항상 올라가지만, 모수가 늘어난 만큼 벌점도 받는다. BIC가 가장 작은 $K$를 고른다.

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, Printf
rng = Xoshiro(6)
# 두 집단이 섞인 데이터: 대기시간 짧은 분출(평균 55)과 긴 분출(평균 80)
x = vcat(55 .+ 6 .* randn(rng, 300), 80 .+ 6 .* randn(rng, 450))
n = length(x)
normal_logpdf(x, μ, σ) = -0.5 * log(2π) - log(σ) - (x - μ)^2 / (2σ^2)
function logsumexp(v)
    m = maximum(v)
    m + log(sum(exp.(v .- m)))
end
function em_gmm(x, K; iters = 500, tol = 1e-8)
    μ = K == 1 ? [mean(x)] : quantile(x, range(0.2, 0.8; length = K)); σ = fill(std(x), K); w = fill(1/K, K)
    ll_old = -Inf
    for it in 1:iters
        L = [log(w[k]) + normal_logpdf(x[i], μ[k], σ[k]) for i in eachindex(x), k in 1:K]
        lse = [logsumexp(L[i, :]) for i in eachindex(x)]
        R = exp.(L .- lse)                     # E-step: 책임도
        Nk = vec(sum(R; dims = 1))             # M-step
        w = Nk ./ length(x)
        μ = [sum(R[:, k] .* x) / Nk[k] for k in 1:K]
        σ = [sqrt(sum(R[:, k] .* (x .- μ[k]).^2) / Nk[k]) for k in 1:K]
        ll = sum(lse)
        if ll - ll_old < tol
            return (; w, μ, σ, ll, it)
        end
        ll_old = ll
    end
    return (; w, μ, σ, ll = ll_old, it = iters)
end
fit = em_gmm(x, 2)
@printf("EM 수렴: %d번 반복, logL = %.2f\n", fit.it, fit.ll)
@printf("비율 %s, 평균 %s, 표준편차 %s\n", round.(fit.w; digits=3), round.(fit.μ; digits=2), round.(fit.σ; digits=2))
# ---- log-sum-exp가 필요한 이유
v = [-1000.0, -1001.0]
@printf("log(sum(exp(v))) 순진하게: %s, logsumexp: %.4f\n", log(sum(exp.(v))), logsumexp(v))
# ---- BIC로 성분 개수 고르기
for K in 1:4
    f = em_gmm(x, K)
    p = 3K - 1
    @printf("K = %d: logL = %9.2f, BIC = %8.2f\n", K, f.ll, -2f.ll + p * log(n))
end
```

실행 결과:

```
EM 수렴: 34번 반복, logL = -2870.75
비율 [0.388, 0.612], 평균 [53.82, 79.53], 표준편차 [5.76, 6.06]
log(sum(exp(v))) 순진하게: -Inf, logsumexp: -999.6867
K = 1: logL =  -3036.38, BIC =  6085.99
K = 2: logL =  -2870.75, BIC =  5774.61
K = 3: logL =  -2869.91, BIC =  5792.79
K = 4: logL =  -2869.89, BIC =  5812.61
```

- EM은 34번 반복해 수렴했고, 추정한 비율(0.39/0.61)·평균(53.8/79.5)·표준편차가 생성에 쓴 값(0.4/0.6, 55/80, 6/6)과 가깝다.
- 로그 확률이 −1000 근처면 `exp`가 0으로 떨어져 `log(sum(exp(v)))`가 `-Inf`가 된다. 최댓값을 빼고 더하는 log-sum-exp는 정확한 값을 준다.
- 로그우도는 성분을 늘릴수록 커지지만, BIC는 K=2에서 가장 작다. 데이터를 만든 실제 구조(두 집단)를 BIC가 골라냈다.

---

이전 장 ← [05. 부트스트랩](../05_bootstrap/) · 다음 장 → [07. MCMC](../07_mcmc/)
