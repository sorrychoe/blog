# 07. MCMC

## Part 1. 방법론 배경

### 개요

- 베이지안 추론의 답은 사후분포 $p(\theta \mid y) \propto p(y\mid\theta)\,p(\theta)$이다. 문제는 정규화 상수를 구하는 적분이 거의 항상 불가능하다는 것이다.

- MCMC(Markov Chain Monte Carlo)는 정규화 상수를 몰라도 사후분포에서 표본을 뽑는 방법이다. 이 장에서는 메트로폴리스–헤이스팅스와 깁스 샘플러를 구현하고, 체인 진단 도구인 유효 표본 크기(ESS)를 계산한다.

### MCMC 이전에는

#### 1. 켤레 사전분포
- 사후분포가 이름 있는 분포가 되도록 사전분포를 골랐다. 계산은 쉽지만 쓸 수 있는 모형이 크게 제한된다.

#### 2. 수치적분과 근사
- 격자 적분이나 라플라스 근사로 사후분포를 계산했다. 모수가 몇 개만 넘어가도 격자 적분은 불가능해지고, 라플라스 근사는 사후분포가 정규분포와 다르면 부정확하다.

#### 3. 독립 표집
- 02장의 몬테카를로는 목표 분포에서 독립 표본을 뽑아야 한다. 복잡한 사후분포에서 독립 표본을 직접 뽑기는 어렵다.

### MCMC의 등장

- Metropolis, N., Rosenbluth, A. W., Rosenbluth, M. N., Teller, A. H., & Teller, E.(1953)의 논문 *"Equation of State Calculations by Fast Computing Machines"* 에서 메트로폴리스 알고리즘이 제안되었다.

- Hastings, W. K.(1970)의 논문 *"Monte Carlo Sampling Methods Using Markov Chains and Their Applications"* 에서 비대칭 제안분포까지 일반화되었다.

- Geman, S., & Geman, D.(1984)의 논문 *"Stochastic Relaxation, Gibbs Distributions, and the Bayesian Restoration of Images"* 에서 깁스 샘플러가 제안되었다.

- Gelfand, A. E., & Smith, A. F. M.(1990)의 논문 *"Sampling-Based Approaches to Calculating Marginal Densities"* 가 이 방법들을 통계학의 베이지안 계산에 도입하면서 베이지안 통계가 실용적인 도구가 되었다.

### 활용 분야

- 계층적 베이지안 모형, 결측자료 대체, 변화점 분석, 공간통계, 토픽 모델(LDA의 깁스 샘플링)에 쓰인다. Stan과 PyMC 같은 확률적 프로그래밍 도구가 내부에서 하는 일이 이것이다.

## Part 2. 핵심 개념

### 마르코프 체인을 쓰는 이유

- MCMC는 정상분포(stationary distribution)가 정확히 목표 분포 $\pi(\theta)$인 마르코프 체인을 설계하고 오래 돌린다.

- 체인의 값들은 서로 상관되어 있지만, 에르고딕 정리에 의해 $\frac1T\sum_t h(\theta_t) \to E_\pi[h(\theta)]$가 성립한다. 따라서 $\pi$에서 뽑은 표본처럼 쓸 수 있다.

### 메트로폴리스–헤이스팅스

- 현재 값 $x$에서 다음을 반복한다.

  1. 제안분포에서 후보 $x' \sim q(\cdot \mid x)$를 뽑는다.
  2. 수락확률 $\alpha = \min\!\left(1, \dfrac{\pi(x')\,q(x\mid x')}{\pi(x)\,q(x'\mid x)}\right)$로 이동하고, 기각되면 제자리에 머문다.

- $\pi$가 비율로만 등장하므로 정규화 상수가 약분된다. 사후분포의 커널 $p(y\mid\theta)p(\theta)$만 알면 된다.

- **랜덤워크 메트로폴리스**: $x' = x + s\,\varepsilon$, $\varepsilon\sim N(0,1)$이면 $q$가 대칭이라 $\alpha = \min(1, \pi(x')/\pi(x))$로 간단해진다.

- **제안 폭 $s$의 선택**: $s$가 너무 작으면 거의 다 수락되지만 체인이 천천히 움직여 자기상관이 커진다. 너무 크면 후보가 늘 엉뚱한 곳에 떨어져 계속 기각된다. 1차원에서는 수락률 40–50%, 고차원에서는 약 23%가 효율적이라고 알려져 있다.

### 깁스 샘플러

- 모수가 여러 개일 때, 나머지가 주어진 조건부분포에서 하나씩 돌아가며 뽑는다.

$$
\theta_1^{(t+1)} \sim p(\theta_1 \mid \theta_2^{(t)}, y),\qquad \theta_2^{(t+1)} \sim p(\theta_2 \mid \theta_1^{(t+1)}, y)
$$

- 켤레 사전분포를 쓰면 완전조건부분포가 이름 있는 분포가 되어 기각 없이 바로 뽑을 수 있다. 수락률이 100%인 메트로폴리스–헤이스팅스의 특수한 경우로 볼 수 있다.

- 완전조건부분포는 결합 사후분포에서 해당 모수와 관련 없는 항을 모두 지우고, 남은 식이 어떤 분포의 커널인지 확인해 유도한다.

### 체인 진단

| 도구 | 확인하는 것 |
|---|---|
| Trace plot | 체인이 한 영역에 갇혀 있지 않은가 |
| Burn-in | 초기값의 영향이 사라진 뒤의 표본만 쓴다 |
| 자기상관 $\rho(k)$ | $k$ 스텝 떨어진 표본끼리 얼마나 비슷한가 |
| ESS | 상관된 표본 $n$개가 독립 표본 몇 개 분량인가 |
| $\hat R$ | 여러 체인이 같은 분포로 수렴했는가 |

$$
\text{ESS} = \frac{n}{1 + 2\sum_{k=1}^\infty \rho(k)}
$$

- MCMC 추정값의 몬테카를로 표준오차는 $\text{sd}/\sqrt{n}$이 아니라 $\text{sd}/\sqrt{\text{ESS}}$이다.

### 변화점 모형

- 연도별 사건 수 $y_t$의 발생률이 어느 시점 $\tau$를 기준으로 $\lambda_1$에서 $\lambda_2$로 바뀌었다고 가정한다. 영국 탄광 사고 데이터의 고전적인 예제이고, 계량경제학의 구조변화(structural break) 검정과 같은 문제이다. 베이지안 변화점 분석은 Carlin, B. P., Gelfand, A. E., & Smith, A. F. M.(1992)의 논문 *"Hierarchical Bayesian Analysis of Changepoint Problems"* 에서 깁스 샘플러로 정리되었다.

- $\tau$는 이산 모수라서 그래디언트 기반 방법(HMC)으로는 다루기 어렵다. 깁스 샘플러에서는 $\tau$의 완전조건부분포($T-1$개 값 위의 이산분포)를 직접 계산해서 뽑으면 된다. 01장의 이산 역변환과 06장의 log-sum-exp를 함께 쓴다.

### 핵심 가정

- 체인이 기약적이고 비주기적이어서 목표 분포로 수렴한다고 가정한다. 사후분포에 서로 떨어진 봉우리가 여러 개 있으면 체인이 한 봉우리에 갇힐 수 있다.

- burn-in 이후의 표본이 정상분포에서 나온 것으로 본다. 수렴 여부는 진단 도구로 확인할 뿐 증명할 수는 없다.

### 장점

- 정규화 상수 없이 사후분포의 커널만으로 표본을 얻는다.

- 이산 모수와 연속 모수가 섞인 복잡한 모형도 조건부분포를 하나씩 다루는 방식으로 풀 수 있다.

## Part 3. 예제

### 코드에 앞서

- 첫 예제는 $\sigma = 2$를 아는 정규분포의 평균 $\mu$를 추정한다. 사전분포는 $N(0, 10^2)$이고, 이 경우 사후분포의 정확한 평균을 알 수 있어 MCMC 결과를 검증할 수 있다.

- 두 번째 예제는 100개 시점의 포아송 사건 수에서 변화점 $\tau$(참값 40)와 두 발생률 $\lambda_1 = 3$, $\lambda_2 = 1$을 깁스 샘플러로 추정한다. 사전분포는 $\text{Gamma}(1, 1)$이다.

### 주의 사항

- 메트로폴리스 체인은 2만 번 돌리고 앞의 5천 번을 burn-in으로 버렸다. 깁스 샘플러는 6천 번 중 앞의 1천 번을 버렸다.

- 표준 라이브러리에는 감마 난수가 없어서, 형상 모수가 정수일 때 지수난수의 합으로 만들었다.

### 1) 메트로폴리스: 제안 폭에 따른 차이

```julia
using Random, Statistics, Printf
rng = Xoshiro(8)
y = 3 .+ 2 .* randn(rng, 50)
logpost(μ) = -sum((y .- μ).^2) / (2 * 4) - μ^2 / (2 * 100)
function metropolis(rng, logpost, init, step, iters)
    chain = zeros(iters); cur = init; lp = logpost(cur); acc = 0
    for t in 1:iters
        prop = cur + step * randn(rng)
        lpp = logpost(prop)
        if log(rand(rng)) < lpp - lp
            cur, lp = prop, lpp; acc += 1
        end
        chain[t] = cur
    end
    chain, acc / iters
end
post_var = 1 / (50/4 + 1/100); post_mean = post_var * sum(y)/4
for step in (0.05, 0.6, 5.0)
    ch, ar = metropolis(rng, logpost, 0.0, step, 20_000)
    kept = ch[5_001:end]
    @printf("step %.2f: 수락률 %.2f, 사후평균 %.3f (정확값 %.3f)\n", step, ar, mean(kept), post_mean)
end
```

```
step 0.05: 수락률 0.94, 사후평균 3.681 (정확값 3.659)
step 0.60: 수락률 0.48, 사후평균 3.649 (정확값 3.659)
step 5.00: 수락률 0.07, 사후평균 3.658 (정확값 3.659)
```

- 제안 폭이 너무 작으면 거의 다 수락되지만(0.94) 체인이 천천히 움직이고, 너무 크면 대부분 기각된다(0.07). 세 경우 모두 사후평균은 정확값 근처에 있지만 효율이 다르다.

### 2) 유효 표본 크기

```julia
function ess(x)
    n = length(x); x = x .- mean(x); v = sum(abs2, x) / n
    s = 0.0
    for k in 1:1000
        ρ = sum(x[1:n-k] .* x[k+1:n]) / (n * v)
        ρ < 0.05 && break
        s += ρ
    end
    n / (1 + 2s)
end
for step in (0.05, 0.6)
    ch, _ = metropolis(rng, logpost, 0.0, step, 20_000)
    @printf("step %.2f: 표본 15,000개의 ESS ≈ %.0f\n", step, ess(ch[5_001:end]))
end
```

```
step 0.05: 표본 15,000개의 ESS ≈ 75
step 0.60: 표본 15,000개의 ESS ≈ 3396
```

- 같은 15,000개 표본이라도 제안 폭 0.05는 독립 표본 약 75개, 0.6은 약 3,400개 분량의 정보만 담고 있다. 표본 개수가 아니라 ESS로 정확도를 판단해야 한다.

### 3) 깁스 샘플러: 변화점 포아송 모형

```julia
T = 100
λ1, λ2, τtrue = 3.0, 1.0, 40
function rpois(rng, λ)                       # 지수 간격으로 만든 포아송 난수
    k, t = 0, 0.0
    while true
        t += -log(1 - rand(rng)) / λ
        t > 1 && return k
        k += 1
    end
end
yc = [rpois(rng, t <= τtrue ? λ1 : λ2) for t in 1:T]
rgamma(rng, a, b) = sum(-log.(1 .- rand(rng, a))) / b    # a가 정수일 때 Gamma(a, 비율 b)
a, b = 1, 1
λa, λb, τ = 2.0, 2.0, 50
τs = Int[]; las = Float64[]; lbs = Float64[]
for it in 1:6_000
    global λa = rgamma(rng, a + sum(yc[1:τ]), b + τ)
    global λb = rgamma(rng, a + sum(yc[τ+1:end]), b + T - τ)
    lp = [sum(yc[1:k]) * log(λa) - k*λa + sum(yc[k+1:end]) * log(λb) - (T - k)*λb for k in 1:T-1]
    w = exp.(lp .- maximum(lp)); w ./= sum(w)
    global τ = searchsortedfirst(cumsum(w), rand(rng))
    if it > 1_000
        push!(τs, τ); push!(las, λa); push!(lbs, λb)
    end
end
@printf("변화점 τ: 사후 최빈값 %d (참값 %d), 95%% 구간 [%d, %d]\n", argmax([count(==(k), τs) for k in 1:T-1]), τtrue, quantile(τs, 0.025), quantile(τs, 0.975))
@printf("λ₁ 사후평균 %.2f (참값 3), λ₂ 사후평균 %.2f (참값 1)\n", mean(las), mean(lbs))
```

```
변화점 τ: 사후 최빈값 40 (참값 40), 95% 구간 [27, 44]
λ₁ 사후평균 2.82 (참값 3), λ₂ 사후평균 1.02 (참값 1)
```

- 변화점의 사후 최빈값이 참값 40과 같고, 두 구간의 발생률도 참값 근처로 추정되었다.

- 변화점의 95% 사후 구간 [27, 44]는 데이터가 변화 시점을 얼마나 정확히 알려 주는지 보여 준다.

---

이전 장 ← [06. EM 알고리즘](../06_em_algorithm/) · 다음 장 → [08. 비모수 추정](../08_nonparametric/)
