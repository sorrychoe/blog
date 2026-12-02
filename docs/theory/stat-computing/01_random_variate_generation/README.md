# 01. 난수 생성: U(0,1) 하나로 모든 분포 만들기

> `rnorm()`, `rexp()`는 어떻게 만들어져 있을까?
> 컴퓨터가 기본으로 주는 건 사실 **0과 1 사이의 균등난수**뿐이다. 나머지 분포는 전부 그걸 변환해서 만든다.
> 이 장에서 그 변환법들을 직접 구현해 보면, 뒤에 나오는 몬테카를로, 부트스트랩, MCMC가 훨씬 친숙해질 것이다.

## 🎯 이 장에서 배우는 것

- **역변환법**: CDF의 역함수에 균등난수를 넣기
- **Box–Muller 변환**: 균등난수 두 개를 정규난수 두 개로 바꾸기
- **기각법 (accept–reject)**: 뽑기 쉬운 분포로 후보를 만들고, 골라서 버리기
- 🚀 **포아송 과정**: 기다리는 시간을 모델링하기 (대기행렬, 고객 도착, 사건 연구 등)

---

## 📖 개념 정리

### 1. 역변환법 (Inverse Transform Method)

$U \sim U(0,1)$이고 $F$가 연속이며 단조증가하는 CDF라면,

$$
X = F^{-1}(U) \quad\Longrightarrow\quad X \sim F
$$

**왜 그럴까?** $P(X \le x) = P(F^{-1}(U) \le x) = P(U \le F(x)) = F(x)$ 이기 때문이다. 한 줄짜리 증명이다.

예) 지수분포 $F(x) = 1 - e^{-\lambda x}$ → $F^{-1}(u) = -\log(1-u)/\lambda$

**이산분포**에서는 역함수 대신 "누적확률이 처음으로 $U$ 이상이 되는 칸"을 고르면 된다.

```
p = [0.1, 0.2, 0.3, 0.4]
누적 = [0.1, 0.3, 0.6, 1.0]
U = 0.45 → 0.3 < 0.45 ≤ 0.6 → X = 3
```

### 2. Box–Muller 변환

정규분포 CDF의 역함수는 닫힌 형태가 없다. 대신 **극좌표**를 쓰면 깔끔하게 풀린다. 독립인 $Z_1, Z_2 \sim N(0,1)$을 2차원 점으로 보면

- 반지름의 제곱 $R^2 = Z_1^2 + Z_2^2 \sim \chi^2_2 = \text{Exp}(1/2)$ → 역변환법으로 $R = \sqrt{-2\log U_1}$
- 각도 $\Theta \sim U(0, 2\pi)$ → $\Theta = 2\pi U_2$

따라서 $Z_1 = R\cos\Theta,\ Z_2 = R\sin\Theta$이다.

### 3. 기각법 (Accept–Reject)

목표 밀도 $f$에서 직접 뽑기 어렵지만, 뽑기 쉬운 $g$에 대해 $f(x) \le M g(x)$가 모든 $x$에서 성립한다면:

1. $Y \sim g$, $U \sim U(0,1)$을 뽑는다
2. $U \le \dfrac{f(Y)}{M g(Y)}$ 이면 $Y$를 **수락**, 아니면 버리고 1로 돌아간다

수락된 $Y$는 정확히 $f$를 따르고, **수락확률은 $1/M$**이다. 그래서 $M$을 작게, 즉 $g$를 $f$와 비슷한 모양으로 고르는 게 효율의 핵심이다.

```
  f(x) ≤ M·g(x)
  ┌───────────────────┐  ← M·g (U(0,1)이면 평평한 지붕)
  │    ▄▄▄            │
  │  ▄█████▄▄  기각     │
  │ ▟█████████▄▄▄      │
  │▟██ 수락 ████████▄▄▄ │
  └───────────────────┘
  0                   1
```

### 4. 포아송 과정

사건이 "기억 없이" 무작위로 발생하고 단위시간당 평균 $\lambda$번 일어난다면

- 사건 간 간격 $\sim \text{Exp}(\lambda)$ (서로 독립)
- 구간 $[0,T]$의 사건 수 $\sim \text{Poisson}(\lambda T)$ → **평균 = 분산 = $\lambda T$**

도착률이 시간에 따라 변하는 **비동질 포아송 과정**은 **thinning**으로 만든다. $\lambda(t) \le \lambda_{\max}$일 때, $\lambda_{\max}$짜리 동질 과정을 만든 뒤 각 사건을 확률 $\lambda(t)/\lambda_{\max}$로만 남기면 된다. 사실 기각법의 시간 버전이다.

> 🔢 **수치해석 포인트**: 이 장에는 따로 없다. (이산 역변환에서 `searchsortedfirst`로 이진탐색을 쓰는 게 작은 알고리즘 요소이다.)

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, Printf
rng = Xoshiro(2024)
# ---- 1) 역변환법: 지수분포
rexp_inv(rng, n, λ) = -log.(1 .- rand(rng, n)) ./ λ
e = rexp_inv(rng, 100_000, 2.0)
@printf("지수(λ=2): 평균 %.4f (이론 0.5), 분산 %.4f (이론 0.25)\n", mean(e), var(e))
# ---- 2) 이산분포 역변환
function rdiscrete(rng, n, p)
    cdf = cumsum(p)
    [searchsortedfirst(cdf, rand(rng)) for _ in 1:n]
end
d = rdiscrete(rng, 100_000, [0.2, 0.5, 0.3])
println("이산분포 빈도: ", round.([mean(d .== k) for k in 1:3]; digits=3))
# ---- 3) Box–Muller
function rnorm_boxmuller(rng, n)
    m = cld(n, 2)
    u1, u2 = rand(rng, m), rand(rng, m)
    r = sqrt.(-2 .* log.(1 .- u1))
    z = vcat(r .* cos.(2π .* u2), r .* sin.(2π .* u2))
    z[1:n]
end
z = rnorm_boxmuller(rng, 100_000)
@printf("Box–Muller: 평균 %.4f, 표준편차 %.4f, P(|Z|>1.96) %.4f\n", mean(z), std(z), mean(abs.(z) .> 1.96))
# ---- 4) 기각법: Beta(2,5), 제안분포 U(0,1)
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
# ---- 5) 포아송 과정과 thinning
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

실행 결과:

```
지수(λ=2): 평균 0.4986 (이론 0.5), 분산 0.2495 (이론 0.25)
이산분포 빈도: [0.2, 0.502, 0.298]
Box–Muller: 평균 -0.0007, 표준편차 0.9969, P(|Z|>1.96) 0.0489
Beta(2,5): 평균 0.2870 (이론 0.2857), 수락률 0.4053 (이론 1/M = 0.4069)
포아송 과정(λ=3, T=10): 도착 수 평균 30.03, 분산 30.40 (이론 둘 다 30)
비동차 포아송(thinning): 도착 수 평균 20.00 (이론 ∫λ = 20)
```

- 역변환법, Box–Muller, 기각법으로 만든 난수의 평균·분산이 모두 이론값과 맞는다.
- Beta(2,5) 기각법의 수락률 0.405는 이론값 $1/M \approx 0.407$과 같다. 제안분포가 목표 분포와 모양이 다를수록 $M$이 커지고 수락률이 떨어진다.
- 포아송 과정의 도착 수는 평균과 분산이 모두 $\lambda T = 30$에 가깝다. thinning으로 만든 비동차 포아송 과정의 도착 수 평균도 $\int_0^{10} \lambda(t)\,dt = 20$과 같다.

---

이전 장 ← [00. Julia 워밍업](../00_julia_warmup/) · 다음 장 → [02. 몬테카를로](../02_monte_carlo/)
