# 06. EM 알고리즘

## Part 1. 방법론 배경

### 개요

- EM(Expectation–Maximization) 알고리즘은 관측할 수 없는 **잠재변수**가 있는 모형의 최대우도 추정값을 구하는 반복 알고리즘이다.

- 각 관측치가 어느 집단에 속하는지 알면 모수 추정은 쉽고, 반대로 모수를 알면 소속을 추측할 수 있다. EM은 이 두 단계를 번갈아 반복한다. 이 장에서는 가우시안 혼합모형을 EM으로 직접 적합한다.

### EM 이전에는

#### 1. 관측 로그우도의 직접 최대화
- 혼합모형의 로그우도는 log 안에 합이 들어 있어서 미분식이 복잡하다. 뉴턴법을 쓰려면 헤시안까지 구해야 하고, 모수 제약(비율의 합이 1, 분산이 양수)도 따로 처리해야 한다.

#### 2. 하드 군집화
- k-평균처럼 각 관측치를 하나의 집단에만 배정했다. 소속의 불확실성을 표현하지 못하고, 확률 모형이 아니어서 모형 비교도 어렵다.

### EM의 등장

- Dempster, A. P., Laird, N. M., & Rubin, D. B.(1977)의 논문 *"Maximum Likelihood from Incomplete Data via the EM Algorithm"* 에서 일반적인 형태로 정리되었다.

- 결측이나 잠재변수가 있는 다양한 문제에서 따로 쓰이던 반복 계산을 하나의 알고리즘으로 묶었고, 매 반복마다 로그우도가 줄지 않는다는 단조성을 증명했다.

- 성분 개수를 고를 때 쓰는 BIC는 Schwarz, G.(1978)의 논문 *"Estimating the Dimension of a Model"* 에서 제안되었다.

### 활용 분야

- 혼합모형을 이용한 고객 세분화, 잠재계층분석, 결측자료 분석, 은닉 마르코프 모형(Baum–Welch), 경기 국면 전환 모형, 토픽 모델의 변분 추론에 쓰인다.

## Part 2. 핵심 개념

### 가우시안 혼합모형

$$
f(x) = \sum_{k=1}^K w_k\,\varphi(x;\mu_k,\sigma_k),\qquad \sum_k w_k = 1
$$

- 생성 과정으로 보면 이해하기 쉽다.

  1. 잠재변수 $z_i \in \{1,\dots,K\}$를 확률 $w$로 뽑는다. 이 값은 관측할 수 없다.
  2. $x_i \mid z_i = k \sim N(\mu_k, \sigma_k^2)$를 뽑는다.

- 관측 로그우도 $\ell(\theta) = \sum_i \log \sum_k w_k\varphi(x_i;\mu_k,\sigma_k)$는 log 안에 합이 들어 있어 직접 최대화하기 어렵다.

### EM 알고리즘

- $z_i$를 알았다면 집단별로 평균과 분산을 구하면 끝이다. EM은 이 점을 이용한다.

- **E-step**: 현재 모수로 각 관측치의 소속 확률(책임도)을 계산한다.

$$
r_{ik} = P(z_i = k \mid x_i, \theta^{(t)}) = \frac{w_k\varphi(x_i;\mu_k,\sigma_k)}{\sum_j w_j\varphi(x_i;\mu_j,\sigma_j)}
$$

- **M-step**: 책임도를 가중치로 쓴 가중 MLE를 구한다.

$$
N_k = \sum_i r_{ik},\quad w_k = \frac{N_k}{n},\quad \mu_k = \frac{\sum_i r_{ik}x_i}{N_k},\quad \sigma_k^2 = \frac{\sum_i r_{ik}(x_i-\mu_k)^2}{N_k}
$$

- **단조성**: 매 반복마다 $\ell(\theta^{(t+1)}) \ge \ell(\theta^{(t)})$가 성립한다(Jensen 부등식으로 증명한다). 구현에서 로그우도가 줄어든다면 코드에 버그가 있다는 뜻이므로, 디버깅 도구로도 쓸 수 있다.

```
  θ⁽⁰⁾ ──E──▶ r⁽⁰⁾ ──M──▶ θ⁽¹⁾ ──E──▶ r⁽¹⁾ ──M──▶ θ⁽²⁾ ...
              │                       │
       "누가 어디에 속하나?"       "그럼 모수는?"
```

### 성분 개수 선택: BIC

$$
\text{BIC} = -2\ell(\hat\theta) + d\log n,\qquad d = 3K - 1
$$

- $d$는 혼합비율 $K-1$개, 평균 $K$개, 표준편차 $K$개를 더한 모수 개수이다.

- $K$를 늘리면 $\ell$은 항상 올라가지만, 늘어난 모수만큼 벌점을 받는다. BIC가 가장 작은 $K$를 고른다.

### 수치 계산에서 주의할 점

- $x_i$가 어떤 성분의 평균에서 멀리 떨어져 있으면 $\varphi(x_i;\mu_k,\sigma_k)$가 $10^{-300}$보다 작아져 0으로 사라진다(언더플로). 모든 성분에서 0이 되면 $r_{ik} = 0/0$이 되어 NaN이 나온다.

- 그래서 로그 공간에서 계산하고, 합은 **log-sum-exp**로 구한다.

$$
\log\sum_j e^{v_j} = m + \log\sum_j e^{v_j - m},\qquad m = \max_j v_j
$$

- 가장 큰 항이 $e^0 = 1$이 되므로 합이 0이 될 수도, 넘칠 수도 없다. 은닉 마르코프 모형, 소프트맥스, 다항 로짓 등 확률을 곱하고 더하는 모든 곳에서 쓰인다.

### 핵심 가정

- 데이터가 정해진 개수의 정규분포 성분이 섞여서 만들어졌다고 가정한다. 성분의 분포 형태가 틀리면 성분 개수도 과대추정되기 쉽다.

- EM은 국소 최댓값으로 수렴한다. 전역 최댓값을 보장하지 않는다.

### 장점

- M-step이 닫힌 해로 풀리는 경우가 많아 구현이 간단하고, 모수 제약이 자동으로 지켜진다.

- 로그우도가 단조 증가하므로 수렴이 안정적이다.

### 한계

| 문제 | 증상 | 대처 |
|---|---|---|
| 국소 최댓값 | 초기값에 따라 결과가 다르다 | 여러 초기값으로 돌려 로그우도가 가장 큰 결과를 고른다 |
| 특이점 | 한 성분이 데이터 1개에 붙어 $\sigma_k\to0$, $\ell\to\infty$ | $\sigma$에 하한을 두거나 사전분포를 추가한다 |
| 라벨 스위칭 | 성분 1과 2의 이름이 실행마다 바뀐다 | $\mu$ 크기순으로 정렬해서 보고한다 |
| 느린 수렴 | 성분이 많이 겹치면 수백 번 반복한다 | SQUAREM 같은 가속 기법을 쓴다 |

## Part 3. 예제

### 코드에 앞서

- 간헐천 분출 대기시간을 흉내 낸 데이터이다. 평균 55(표준편차 6)인 짧은 분출 300개와 평균 80(표준편차 6)인 긴 분출 450개를 섞었다. 참 비율은 0.4/0.6이다.

- E-step의 책임도는 log-sum-exp로 정규화하고, 로그우도 증가량이 $10^{-8}$보다 작아지면 멈춘다.

### 주의 사항

- 초기 평균은 데이터의 분위수(20%–80% 구간을 등간격으로)로 잡았다. 초기값을 무작위로 잡으면 실행마다 국소 최댓값이 달라질 수 있다.

### 1) 가우시안 혼합모형 적합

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
```

```
EM 수렴: 34번 반복, logL = -2870.75
비율 [0.388, 0.612], 평균 [53.82, 79.53], 표준편차 [5.76, 6.06]
```

- 34번 반복해 수렴했다. 추정한 비율(0.39/0.61), 평균(53.8/79.5), 표준편차가 생성에 쓴 값(0.4/0.6, 55/80, 6/6)과 가깝다.

### 2) log-sum-exp가 필요한 이유

```julia
v = [-1000.0, -1001.0]
@printf("log(sum(exp(v))) 순진하게: %s, logsumexp: %.4f\n", log(sum(exp.(v))), logsumexp(v))
```

```
log(sum(exp(v))) 순진하게: -Inf, logsumexp: -999.6867
```

- 로그 확률이 −1000 근처면 `exp`가 0으로 떨어져 순진한 계산은 `-Inf`가 된다. 최댓값을 빼고 계산하면 정확한 값이 나온다.

### 3) BIC로 성분 개수 고르기

```julia
for K in 1:4
    f = em_gmm(x, K)
    p = 3K - 1
    @printf("K = %d: logL = %9.2f, BIC = %8.2f\n", K, f.ll, -2f.ll + p * log(n))
end
```

```
K = 1: logL =  -3036.38, BIC =  6085.99
K = 2: logL =  -2870.75, BIC =  5774.61
K = 3: logL =  -2869.91, BIC =  5792.79
K = 4: logL =  -2869.89, BIC =  5812.61
```

- 로그우도는 성분을 늘릴수록 커지지만, BIC는 $K=2$에서 가장 작다. 데이터를 만든 실제 구조(두 집단)를 BIC가 골라냈다.

---

이전 장 ← [05. 부트스트랩](../05_bootstrap/) · 다음 장 → [07. MCMC](../07_mcmc/)
