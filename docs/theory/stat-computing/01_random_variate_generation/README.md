# 01. 난수 생성

## Part 1. 방법론 배경

### 개요

- 컴퓨터가 기본으로 주는 난수는 $U(0,1)$ 균등난수뿐이다. 정규분포, 지수분포, 베타분포 같은 나머지 분포는 모두 이 균등난수를 **변환**해서 만든다.

- 이 장에서는 대표적인 변환법인 역변환법, Box–Muller 변환, 기각법, 그리고 포아송 과정의 생성을 직접 구현한다. 뒤에 나오는 몬테카를로, 부트스트랩, MCMC가 모두 이 위에서 돌아간다.

### 변환법 이전에는

#### 1. 난수표
- 미리 만들어 둔 난수표에서 숫자를 읽어 썼다. 양이 제한되어 있고, 원하는 분포로 바꾸는 방법도 체계적이지 않았다.

#### 2. 물리적 장치
- 주사위, 룰렛, 방사성 붕괴 같은 물리 현상을 이용했다. 재현이 불가능하고 속도가 느려 대규모 시뮬레이션에는 맞지 않았다.

### 변환법의 등장

- von Neumann, J.(1951)의 *"Various Techniques Used in Connection with Random Digits"* 에서 기각법이 제안되었다.

- Box, G. E. P., & Muller, M. E.(1958)의 논문 *"A Note on the Generation of Random Normal Deviates"* 에서 균등난수 두 개로 정규난수 두 개를 만드는 방법이 제안되었다.

- Lewis, P. A. W., & Shedler, G. S.(1979)의 논문 *"Simulation of Nonhomogeneous Poisson Processes by Thinning"* 에서 시간에 따라 도착률이 변하는 포아송 과정을 만드는 thinning이 제안되었다.

- 이 방법들은 하나의 균등난수 생성기만 잘 만들어 두면, 어떤 분포든 재현 가능하게 만들 수 있다는 틀을 세웠다.

### 활용 분야

- 모든 시뮬레이션의 출발점이다. 몬테카를로 적분, 부트스트랩, MCMC, 대기행렬 모형, 고객 도착이나 사건 발생의 모델링에 쓰인다.

## Part 2. 핵심 개념

### 역변환법

- $U \sim U(0,1)$이고 $F$가 연속이며 단조증가하는 CDF라면 다음이 성립한다.

$$
X = F^{-1}(U) \quad\Longrightarrow\quad X \sim F
$$

- 증명은 한 줄이다. $P(X \le x) = P(F^{-1}(U) \le x) = P(U \le F(x)) = F(x)$.

- 예를 들어 지수분포 $F(x) = 1 - e^{-\lambda x}$의 역함수는 $F^{-1}(u) = -\log(1-u)/\lambda$이다.

- **이산분포**에서는 역함수 대신 누적확률이 처음으로 $U$ 이상이 되는 칸을 고른다.

```
p    = [0.1, 0.2, 0.3, 0.4]
누적 = [0.1, 0.3, 0.6, 1.0]
U = 0.45 → 0.3 < 0.45 ≤ 0.6 → X = 3
```

### Box–Muller 변환

- 정규분포의 CDF는 역함수가 닫힌 형태로 없다. 대신 독립인 $Z_1, Z_2 \sim N(0,1)$을 2차원 점으로 보고 **극좌표**로 바꾸면 깔끔하게 풀린다.

- 반지름의 제곱 $R^2 = Z_1^2 + Z_2^2 \sim \chi^2_2 = \text{Exp}(1/2)$이므로 역변환법으로 $R = \sqrt{-2\log U_1}$이다.

- 각도 $\Theta \sim U(0, 2\pi)$이므로 $\Theta = 2\pi U_2$이다.

- 따라서 $Z_1 = R\cos\Theta,\ Z_2 = R\sin\Theta$이다.

### 기각법

- 목표 밀도 $f$에서 직접 뽑기 어렵지만, 뽑기 쉬운 밀도 $g$에 대해 모든 $x$에서 $f(x) \le M g(x)$가 성립한다고 하자.

  1. $Y \sim g$와 $U \sim U(0,1)$을 뽑는다.
  2. $U \le \dfrac{f(Y)}{M g(Y)}$이면 $Y$를 수락하고, 아니면 버리고 1로 돌아간다.

- 수락된 $Y$는 정확히 $f$를 따르고, 수락확률은 $1/M$이다. 따라서 $g$를 $f$와 비슷한 모양으로 골라 $M$을 작게 만드는 것이 효율의 핵심이다.

### 포아송 과정

- 사건이 기억 없이 무작위로 일어나고 단위시간당 평균 $\lambda$번 발생한다면, 사건 간 간격은 서로 독립인 $\text{Exp}(\lambda)$를 따른다.

- 구간 $[0,T]$의 사건 수는 $\text{Poisson}(\lambda T)$를 따르므로 평균과 분산이 모두 $\lambda T$이다.

- 도착률이 시간에 따라 변하는 **비동질 포아송 과정**은 thinning으로 만든다. $\lambda(t) \le \lambda_{\max}$일 때 $\lambda_{\max}$짜리 동질 과정을 만든 뒤, 각 사건을 확률 $\lambda(t)/\lambda_{\max}$로만 남긴다. 기각법을 시간 축에 적용한 것이다.

### 핵심 가정

- 바탕이 되는 균등난수 생성기가 충분히 좋은 품질(긴 주기, 낮은 상관)을 가진다고 가정한다. Julia의 기본 생성기인 Xoshiro256++는 이 조건을 만족한다.

- 역변환법은 $F^{-1}$을 계산할 수 있어야 하고, 기각법은 $f \le Mg$를 만족하는 상수 $M$을 알아야 한다.

### 장점

- 생성 방법이 정확하다. 근사가 아니라 목표 분포를 그대로 따르는 표본을 만든다.

- 시드만 고정하면 결과를 완전히 재현할 수 있다.

## Part 3. 예제

### 코드에 앞서

- 각 생성법으로 만든 표본의 평균, 분산, 빈도를 이론값과 비교한다.

- Julia에는 `randn`, `randexp`가 이미 있지만, 여기서는 모두 `rand`(균등난수)에서 출발해 직접 만든다.

### 주의 사항

- 이산 역변환에서 누적확률을 찾을 때는 `searchsortedfirst`로 이진탐색을 한다. 칸이 많을 때 선형 탐색보다 훨씬 빠르다.

### 1) 역변환법: 지수분포

```julia
using Random, Statistics, Printf
rng = Xoshiro(2024)
rexp_inv(rng, n, λ) = -log.(1 .- rand(rng, n)) ./ λ
e = rexp_inv(rng, 100_000, 2.0)
@printf("지수(λ=2): 평균 %.4f (이론 0.5), 분산 %.4f (이론 0.25)\n", mean(e), var(e))
```

```
지수(λ=2): 평균 0.4986 (이론 0.5), 분산 0.2495 (이론 0.25)
```

- $\lambda = 2$인 지수분포의 평균 $1/\lambda = 0.5$, 분산 $1/\lambda^2 = 0.25$와 맞는다.

### 2) 이산분포 역변환

```julia
function rdiscrete(rng, n, p)
    cdf = cumsum(p)
    [searchsortedfirst(cdf, rand(rng)) for _ in 1:n]
end
d = rdiscrete(rng, 100_000, [0.2, 0.5, 0.3])
println("이산분포 빈도: ", round.([mean(d .== k) for k in 1:3]; digits=3))
```

```
이산분포 빈도: [0.2, 0.502, 0.298]
```

- 확률 $[0.2, 0.5, 0.3]$으로 지정한 이산분포의 빈도가 그대로 재현된다.

### 3) Box–Muller

```julia
function rnorm_boxmuller(rng, n)
    m = cld(n, 2)
    u1, u2 = rand(rng, m), rand(rng, m)
    r = sqrt.(-2 .* log.(1 .- u1))
    z = vcat(r .* cos.(2π .* u2), r .* sin.(2π .* u2))
    z[1:n]
end
z = rnorm_boxmuller(rng, 100_000)
@printf("Box–Muller: 평균 %.4f, 표준편차 %.4f, P(|Z|>1.96) %.4f\n", mean(z), std(z), mean(abs.(z) .> 1.96))
```

```
Box–Muller: 평균 -0.0007, 표준편차 0.9969, P(|Z|>1.96) 0.0489
```

- 평균 0, 표준편차 1에 가깝고, $|Z| > 1.96$의 비율도 이론값 0.05와 맞는다.

### 4) 기각법: Beta(2,5)

```julia
f_beta25(x) = 30 * x * (1 - x)^4             # Beta(2,5) 밀도
const M = f_beta25(0.2)                       # 최댓값 = 2.4576
function rbeta25_ar(rng, n)
    out, tries = Float64[], 0
    while length(out) < n
        x, u = rand(rng), rand(rng)
        tries += 1
        u <= f_beta25(x) / M && push!(out, x)
    end
    out, n / tries
end
b, acc = rbeta25_ar(rng, 50_000)
@printf("Beta(2,5): 평균 %.4f (이론 %.4f), 수락률 %.4f (이론 1/M = %.4f)\n", mean(b), 2/7, acc, 1/M)
```

```
Beta(2,5): 평균 0.2870 (이론 0.2857), 수락률 0.4053 (이론 1/M = 0.4069)
```

- 제안분포를 $U(0,1)$로 잡았으므로 $M$은 Beta(2,5) 밀도의 최댓값이다. 실제 수락률 0.405가 이론값 $1/M \approx 0.407$과 같다.

- 제안분포가 목표 분포와 모양이 다를수록 $M$이 커지고 수락률이 떨어진다.

### 5) 포아송 과정과 thinning

```julia
function poisson_arrivals(rng, λ, T)
    t, out = 0.0, Float64[]
    while true
        t += -log(1 - rand(rng)) / λ
        t > T && return out
        push!(out, t)
    end
end
counts = [length(poisson_arrivals(rng, 3.0, 10.0)) for _ in 1:20_000]
@printf("포아송 과정(λ=3, T=10): 도착 수 평균 %.2f, 분산 %.2f (이론 둘 다 30)\n", mean(counts), var(counts))
λfun(t) = 2 + 2sin(π * t / 5)                 # 시간에 따라 변하는 도착률, 최댓값 4
thinning(rng, λfun, λmax, T) = filter(t -> rand(rng) <= λfun(t) / λmax, poisson_arrivals(rng, λmax, T))
c2 = [length(thinning(rng, λfun, 4.0, 10.0)) for _ in 1:20_000]
@printf("비동차 포아송(thinning): 도착 수 평균 %.2f (이론 ∫λ = 20)\n", mean(c2))
```

```
포아송 과정(λ=3, T=10): 도착 수 평균 30.03, 분산 30.40 (이론 둘 다 30)
비동차 포아송(thinning): 도착 수 평균 20.00 (이론 ∫λ = 20)
```

- 동질 포아송 과정의 도착 수는 평균과 분산이 모두 $\lambda T = 30$에 가깝다.

- thinning으로 만든 비동질 포아송 과정의 도착 수 평균도 $\int_0^{10} \lambda(t)\,dt = 20$과 같다.

---

이전 장 ← [00. Julia 워밍업](../00_julia_warmup/) · 다음 장 → [02. 몬테카를로 적분](../02_monte_carlo/)
