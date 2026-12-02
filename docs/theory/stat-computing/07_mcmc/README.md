# 07. MCMC: 메트로폴리스–헤이스팅스와 깁스 샘플러

> 베이지안 추론의 답은 사후분포 $p(\theta \mid y) \propto p(y\mid\theta)\,p(\theta)$이다.
> 문제는 분모(정규화 상수)를 계산하는 적분이 거의 항상 불가능하다는 것이다.
> MCMC는 **정규화 상수를 몰라도** 사후분포에서 표본을 뽑는 방법이다. Stan이나 PyMC가 내부에서 하는 일을 직접 만들어 본다.

## 🎯 이 장에서 배우는 것

- 마르코프 체인이 목표분포로 수렴한다는 아이디어
- **메트로폴리스–헤이스팅스(MH)** 알고리즘과 step size 튜닝
- **깁스 샘플러**와 완전조건부분포 유도
- 체인 진단: **자기상관**과 **유효표본크기(ESS)**
- 🚀 이산 모수가 섞인 모형: 변화점 분석

---

## 📖 개념 정리

### 1. 왜 마르코프 체인인가?

02장의 몬테카를로는 **독립** 표본이 필요했다. 하지만 복잡한 사후분포에서 독립 표본을 뽑는 건 어렵다. MCMC는 대신 이렇게 한다.

> 정상분포(stationary distribution)가 정확히 $\pi(\theta)$인 마르코프 체인을 설계하고, 오래 돌린다.

그러면 체인의 값들은 (서로 상관되어 있긴 하지만) $\pi$에서 뽑은 표본처럼 쓸 수 있다. 에르고딕 정리 덕분에 $\frac1T\sum_t h(\theta_t) \to E_\pi[h(\theta)]$가 성립하기 때문이다.

### 2. 메트로폴리스–헤이스팅스

현재 값 $x$에서:

1. 제안분포에서 후보 $x' \sim q(\cdot \mid x)$를 뽑는다
2. 수락확률 $\alpha = \min\!\left(1, \dfrac{\pi(x')\,q(x\mid x')}{\pi(x)\,q(x'\mid x)}\right)$로 이동하고, 기각되면 **제자리에 머문다**

**포인트**: $\pi$가 비율로만 등장하니까 **정규화 상수가 약분된다!** 사후분포의 커널 $p(y\mid\theta)p(\theta)$만 알면 된다.

**랜덤워크 메트로폴리스**: $x' = x + s\,\varepsilon$, $\varepsilon\sim N(0,1)$이면 $q$가 대칭이라 $\alpha = \min(1, \pi(x')/\pi(x))$로 간단해진다.

**step size $s$의 딜레마**

```
s 너무 작음:  수락률 ~99%, 하지만 거북이처럼 움직임    ╱╲╱╲╱╲  (자기상관 ↑)
s 너무 큼:    후보가 늘 엉뚱한 곳 → 계속 기각           ▁▁▁█▁▁▁▁█  (제자리 ↑)
s 적당함:     수락률 20~50%, 잘 섞임                    ╱╲╲╱╱╲╱╲
```

### 3. 깁스 샘플러

모수가 여러 개일 때 **하나씩 돌아가며 나머지가 주어진 조건부분포에서** 뽑는다.

$$
\theta_1^{(t+1)} \sim p(\theta_1 \mid \theta_2^{(t)}, y),\qquad \theta_2^{(t+1)} \sim p(\theta_2 \mid \theta_1^{(t+1)}, y)
$$

켤레(conjugate) 사전분포를 쓰면 완전조건부분포가 이름 있는 분포가 돼서 기각 없이 바로 뽑을 수 있다. MH의 특수한 경우(수락률 100%)로 볼 수도 있다.

**완전조건부분포 유도 요령**: 결합 사후분포 $p(\theta_1, \theta_2 \mid y)$에서 $\theta_1$과 관련 없는 항을 전부 지우고, 남은 식이 어떤 분포의 커널인지 알아보면 된다.

### 4. 체인 진단

| 도구 | 확인하는 것 |
|---|---|
| **Trace plot** | 체인이 한 영역에 갇혀 있지 않은가? |
| **Burn-in** | 초기값의 영향이 사라진 뒤의 표본만 사용 |
| **자기상관 $\rho(k)$** | $k$ 스텝 떨어진 표본끼리 얼마나 비슷한가? |
| **ESS** | 상관된 표본 $n$개 = 독립 표본 몇 개 분량? |
| $\hat R$ | 여러 체인이 같은 분포로 수렴했나? (생각해 볼 질문) |

$$
\text{ESS} = \frac{n}{1 + 2\sum_{k=1}^\infty \rho(k)}
$$

MCMC 추정값의 몬테카를로 SE는 $\text{sd}/\sqrt{n}$이 아니라 $\text{sd}/\sqrt{\text{ESS}}$이다!

### 5. 🚀 변화점 모형

연도별 사건 수 $y_t$의 발생률이 어느 해 $k$를 기점으로 $\lambda_1 \to \lambda_2$로 바뀌었다고 가정한다. (영국 탄광 사고 데이터의 고전적인 예제이다. 1890년 전후 안전규제 도입의 효과를 보는 분석이다.) 경제학에서는 구조변화(structural break) 검정과 같은 문제이다.

$k$는 **이산 모수**라서 그래디언트 기반 방법(HMC)으로는 다루기 어렵지만, 깁스에서는 $k$의 완전조건부분포($T-1$개 값 위의 이산분포)를 직접 계산해서 뽑으면 그만이다. 01장 이산 역변환 + 06장 log-sum-exp의 합작품이다.

> 🔢 **수치해석 포인트**: 이 장에는 따로 없다. (MH의 수락 판정을 로그 스케일로 하는 것, $k$ 샘플링에서 최댓값을 빼고 정규화하는 것은 06장의 log-sum-exp를 재사용한 것이다.)

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, Printf
rng = Xoshiro(8)
# ---- 1) 메트로폴리스: 정규분포 평균의 사후분포 (사전 N(0, 10²), σ = 2 알려짐)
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
# ---- 2) 유효 표본 크기(ESS)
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
# ---- 3) 깁스 샘플러: 변화점 포아송 모형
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

실행 결과:

```
step 0.05: 수락률 0.94, 사후평균 3.681 (정확값 3.659)
step 0.60: 수락률 0.48, 사후평균 3.649 (정확값 3.659)
step 5.00: 수락률 0.07, 사후평균 3.658 (정확값 3.659)
step 0.05: 표본 15,000개의 ESS ≈ 75
step 0.60: 표본 15,000개의 ESS ≈ 3396
변화점 τ: 사후 최빈값 40 (참값 40), 95% 구간 [27, 44]
λ₁ 사후평균 2.82 (참값 3), λ₂ 사후평균 1.02 (참값 1)
```

- 제안 폭(step)이 너무 작으면 거의 다 수락되지만(0.94) 체인이 천천히 움직이고, 너무 크면 대부분 거절된다(0.07). 중간 폭(수락률 약 0.5)이 가장 효율적이다.
- ESS가 이를 숫자로 보여 준다. 같은 15,000개 표본이라도 step 0.05는 독립 표본 약 75개, step 0.6은 약 3,400개의 정보만 담고 있다.
- 깁스 샘플러가 변화점을 참값 40에서 찾았고, 두 구간의 사건 발생률도 참값 근처로 추정했다. 변화점의 사후 구간 [27, 44]는 데이터가 변화 시점을 얼마나 정확히 알려 주는지 보여 준다.

---

이전 장 ← [06. EM 알고리즘](../06_em_algorithm/) · 다음 장 → [08. 비모수 추정](../08_nonparametric/)
