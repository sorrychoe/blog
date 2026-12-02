# 03. OLS를 바닥부터: 정규방정식, QR 분해, 강건 표준오차

> `lm(y ~ x)` 한 줄 뒤에서는 어떤 계산이 돌아가고 있을까?
> 교과서의 $\hat\beta = (X'X)^{-1}X'y$를 **그대로** 코딩하면 왜 위험한지, 실제 소프트웨어는 어떻게 계산하는지,
> 그리고 계량경제학의 단골 손님인 **이분산-강건 표준오차**까지 직접 만들어 본다.

## 🎯 이 장에서 배우는 것

- 정규방정식과 QR 분해, 두 가지 OLS 계산법
- 표준오차, t 통계량, $R^2$를 직접 계산하기
- White(HC0) / HC1 샌드위치 표준오차
- 🔢 **조건수(condition number)**가 정확도를 어떻게 망가뜨리는지 눈으로 확인하기
- 🚀 이분산이 있는 임금 방정식 추정

---

## 📖 개념 정리

### 1. OLS의 두 얼굴

$$
\hat\beta = \arg\min_\beta \|y - X\beta\|^2 \quad\Longrightarrow\quad X'X\hat\beta = X'y \;\;(\text{정규방정식})
$$

**방법 A: 정규방정식.** $X'X$를 만들어서 푼다. 빠르고 간단하다.
**방법 B: QR 분해.** $X = QR$ ($Q$: 열이 정규직교인 $n\times p$, $R$: $p\times p$ 상삼각)로 분해하면

$$
X'X\beta = X'y \;\Rightarrow\; R'Q'QR\beta = R'Q'y \;\Rightarrow\; R\beta = Q'y
$$

$R$이 상삼각이라 **후진대입**으로 풀린다. R의 `lm()`, Stata의 `regress`가 이 방식(또는 변형)을 쓴다.

### 2. 🔢 수치해석 포인트: 왜 QR인가? 조건수 이야기

**조건수** $\kappa(A) = \sigma_{\max}/\sigma_{\min}$ (최대 특이값 ÷ 최소 특이값)는 "입력의 작은 오차가 출력에서 얼마나 증폭되는가"를 나타낸다. 대략

$$
\text{해의 상대오차} \;\lesssim\; \kappa \times \varepsilon_{\text{mach}},\qquad \varepsilon_{\text{mach}} \approx 2.2\times 10^{-16}
$$

그리고 핵심 사실 하나:

$$
\kappa(X'X) = \kappa(X)^2
$$

$X'X$를 만드는 순간 조건수가 **제곱**이 된다. $\kappa(X) = 10^8$이면 QR은 소수점 아래 8자리 정도의 정확도를 지키지만, 정규방정식은 $\kappa = 10^{16}$이 되어 유효숫자가 하나도 안 남을 수 있다.

언제 $\kappa(X)$가 커질까? **다중공선성**이 있을 때, 그리고 변수들의 **스케일이 크게 다를 때**(예: 연소득(원)과 나이)이다.

### 3. 고전적 추론 (동분산 가정)

$$
\hat\sigma^2 = \frac{e'e}{n-p},\qquad \widehat{\mathrm{Var}}(\hat\beta) = \hat\sigma^2 (X'X)^{-1},\qquad t_j = \frac{\hat\beta_j}{\mathrm{SE}_j},\qquad R^2 = 1 - \frac{\sum e_i^2}{\sum (y_i-\bar y)^2}
$$

### 4. 이분산-강건 표준오차 (샌드위치 추정량)

$\mathrm{Var}(u_i \mid x_i) = \sigma_i^2$가 관측치마다 다르면 위 공식은 틀린다. 일반적인 분산은

$$
\mathrm{Var}(\hat\beta) = \underbrace{(X'X)^{-1}}_{\text{빵}}\;\underbrace{\left(\sum_i \sigma_i^2 x_i x_i'\right)}_{\text{고기}}\;\underbrace{(X'X)^{-1}}_{\text{빵}}
$$

White(1980)는 모르는 $\sigma_i^2$ 자리에 $e_i^2$를 넣어도 일치추정량이 된다는 걸 보였다.

| 종류 | 고기 부분 | 비고 |
|---|---|---|
| HC0 | $\sum e_i^2 x_i x_i'$ | White 원본 |
| HC1 | HC0 × $\frac{n}{n-p}$ | Stata `, robust`의 기본값 |
| HC2, HC3 | 레버리지 $h_{ii}$로 보정 | 소표본에서 더 좋다 (생각해 볼 질문 참고) |

### 5. 🚀 Mincer 임금 방정식

$$
\log(\text{wage}) = \beta_0 + \beta_1\,\text{educ} + \beta_2\,\text{exper} + \beta_3\,\text{exper}^2 + u
$$

$\beta_1$은 "교육 1년의 수익률"(대략 8%)로 해석되고, $\text{exper}^2$ 항은 경험의 수익이 체감한다는 걸 나타낸다. 실제 데이터에서도 고학력층의 임금 분산이 더 커서 **이분산이 거의 항상 존재**한다.

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(11)
n = 2_000
educ  = rand(rng, 9:20, n) .+ 0.0
exper = rand(rng, n) .* 30
ε = randn(rng, n) .* (0.2 .+ 0.02 .* exper)          # 경력이 길수록 오차가 커지는 이분산
logw = 1.0 .+ 0.08 .* educ .+ 0.04 .* exper .- 0.0007 .* exper.^2 .+ ε
X = hcat(ones(n), educ, exper, exper.^2)
y = logw
# ---- 1) 정규방정식 vs QR vs 백슬래시
b_normal = (X'X) \ (X'y)
F = qr(X); b_qr = F.R \ (Matrix(F.Q)' * y)
b_bs = X \ y
println("정규방정식: ", round.(b_normal; digits=5))
println("QR        : ", round.(b_qr; digits=5))
println("X \\ y     : ", round.(b_bs; digits=5))
# ---- 2) 조건수: 단위가 크게 다른 변수
Xbad = hcat(ones(n), educ .* 1e6, exper, exper.^2)
@printf("cond(X) = %.1e, cond(X'X) = %.1e, cond(Xbad'Xbad) = %.1e\n", cond(X), cond(X'X), cond(Xbad'Xbad))
# ---- 3) 고전적 표준오차 vs HC0/HC1
k = size(X, 2); e = y - X*b_bs
XtXi = inv(X'X)
se_classic = sqrt.(diag(sum(abs2, e)/(n - k) .* XtXi))
meat = X' * (X .* e.^2)
V_hc0 = XtXi * meat * XtXi
se_hc0 = sqrt.(diag(V_hc0)); se_hc1 = se_hc0 .* sqrt(n/(n - k))
println("계수      SE(고전)  SE(HC0)  SE(HC1)")
for (j, nm) in enumerate(["상수", "교육", "경력", "경력²"])
    @printf("%-6s %9.5f %9.5f %9.5f\n", nm, se_classic[j], se_hc0[j], se_hc1[j])
end
# ---- 4) 수익률 해석
@printf("교육 1년의 임금 효과: %.2f%%,  경력 수익이 최대가 되는 시점: %.1f년\n", 100*(exp(b_bs[2]) - 1), -b_bs[3]/(2b_bs[4]))
```

실행 결과:

```
정규방정식: [0.91842, 0.08529, 0.04227, -0.00079]
QR        : [0.91842, 0.08529, 0.04227, -0.00079]
X \ y     : [0.91842, 0.08529, 0.04227, -0.00079]
cond(X) = 2.1e+03, cond(X'X) = 4.4e+06, cond(Xbad'Xbad) = 5.8e+15
계수      SE(고전)  SE(HC0)  SE(HC1)
상수     0.06047   0.05524   0.05530
교육     0.00341   0.00339   0.00339
경력     0.00542   0.00493   0.00494
경력²    0.00017   0.00019   0.00019
교육 1년의 임금 효과: 8.90%,  경력 수익이 최대가 되는 시점: 26.6년
```

- 정규방정식, QR, 백슬래시(`X \ y`)가 모두 같은 계수를 준다. 이 데이터처럼 조건이 좋으면 어느 방법이든 괜찮다.
- $X'X$의 조건수는 $X$의 조건수의 제곱이다. 변수 하나의 단위를 $10^6$배 키우자 조건수가 $10^{15}$을 넘었다. 배정밀도의 유효숫자(약 16자리)를 거의 다 잃는 수준이라, 이때는 정규방정식 대신 QR을 써야 한다.
- 오차가 경력에 따라 커지는 이분산 데이터라서 경력 계수의 고전적 표준오차와 HC0/HC1이 다르다. 교육 1년의 임금 효과는 약 8.9%다.

---

이전 장 ← [02. 몬테카를로](../02_monte_carlo/) · 다음 장 → [04. 최대우도와 뉴턴법](../04_mle_newton/)
