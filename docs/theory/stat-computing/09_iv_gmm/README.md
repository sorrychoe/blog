# 09. 도구변수와 GMM: 내생성을 다루는 계량경제학의 핵심 도구

> "교육을 1년 더 받으면 임금이 몇 % 오를까?" OLS로 회귀하면 답이 나오긴 한다. 그런데 머리가 좋은 사람이 교육도 더 받고 임금도 더 받는다면?
> 그 숫자에는 교육의 효과와 **능력의 효과**가 섞여 있다.
> 도구변수(IV)와 GMM은 이런 **내생성** 문제를 풀기 위한 계량경제학의 대표 무기이다.

## 🎯 이 장에서 배우는 것

- 내생성과 OLS 편향이 생기는 원리
- **2SLS**의 두 가지 얼굴: 투영 공식과 "OLS 두 번"
- 2SLS 표준오차를 손으로 계산할 때 흔히 하는 실수
- **약한 도구변수** 진단: 1단계 F
- **효율적 2단계 GMM**과 과대식별 검정(**Hansen J**)
- 🔢 n×n 행렬을 만들지 않는 계산
- 🚀 능력 편향과 교육 수익률

---

## 📖 개념 정리

### 1. 내생성: OLS가 틀리는 이유

$$
y_i = x_i'\beta + u_i,\qquad E[x_iu_i] \ne 0 \;\Longrightarrow\; \hat\beta_{OLS} \xrightarrow{p} \beta + E[x_ix_i']^{-1}E[x_iu_i] \ne \beta
$$

내생성이 생기는 세 가지 대표 원인:

- **누락변수**: 능력 → 교육, 능력 → 임금
- **동시성**: 가격과 수량이 수요와 공급에서 동시에 결정됨
- **측정오차**: 설명변수가 오차를 포함하면 감쇠편향(attenuation bias)

### 2. 도구변수의 두 조건

도구변수 $z_i$는

1. **관련성(relevance)**: $E[z_ix_i'] $가 full rank → $z$가 $x$를 충분히 움직여야 한다 (검정 가능 ✅)
2. **외생성(exogeneity / 배제제약)**: $E[z_iu_i] = 0$ → $z$는 $x$를 통해서만 $y$에 영향을 줘야 한다 (일반적으로 검정 불가 ❌)

```
   z ──▶ x ──▶ y
          ▲   ▲
          └ u ┘      z → y 직접 경로(─ ─▶)가 있으면 안 됨
```

### 3. 2SLS

$$
\hat\beta_{2SLS} = (X'P_ZX)^{-1}X'P_Zy,\qquad P_Z = Z(Z'Z)^{-1}Z'
$$

**OLS 두 번으로 보는 법**

1. 1단계: $X$를 $Z$에 회귀해서 $\hat X = P_ZX$ (외생적인 변동만 남기기)
2. 2단계: $y$를 $\hat X$에 회귀

⚠️ **함정**: 2단계 회귀에서 소프트웨어가 출력하는 SE는 **틀린다.** 잔차를 $y - \hat X\hat\beta$로 계산하기 때문이다. 올바른 잔차는 $\hat u = y - X\hat\beta$이다.

### 4. 🔢 수치해석 포인트: n×n 행렬 피하기

$P_Z$는 $n\times n$이다. $n = 10^6$이면 원소가 $10^{12}$개, 메모리로는 8TB이다 😱. 하지만 $P_Z$가 대칭이고 멱등($P_Z^2 = P_Z$)이니까

$$
X'P_ZX = \hat X'\hat X,\qquad \hat X = Z(Z\backslash X)\;\;(\text{QR로 } O(nL^2))
$$

로 계산하면 $O(nL)$ 메모리면 충분하다. **"수식은 행렬로 쓰되, 계산은 큰 행렬을 만들지 않고"**가 계량 프로그래밍의 기본 원칙이다. 03장 샌드위치 SE에서 `Diagonal(e.^2)`를 피한 것도 같은 맥락이다.

### 5. 약한 도구변수

관련성이 약하면(1단계에서 $z$가 $x$를 거의 설명하지 못하면) 2SLS는

- OLS 방향으로 **편향**되고
- 분포가 정규분포와 거리가 멀어져서 **SE와 신뢰구간을 믿을 수 없다.**

진단: 1단계 회귀에서 제외된 도구변수들의 결합 F 통계량. **F < 10**이면 의심한다 (Staiger & Stock, 1997; 최근에는 더 엄격한 기준도 많다).

### 6. GMM과 Hansen J 검정

적률조건 $E[z_i(y_i - x_i'\beta)] = 0$ ($L$개 식, $K$개 미지수)에서

$$
\hat\beta_{GMM} = \arg\min_\beta\; \bar g(\beta)'\,W\,\bar g(\beta),\qquad \bar g(\beta) = \frac1n Z'(y - X\beta)
$$

| 가중행렬 $W$ | 결과 |
|---|---|
| $(Z'Z/n)^{-1}$ | 2SLS (동분산일 때 효율적) |
| $\hat S^{-1}$, $\hat S = \frac1n\sum\hat u_i^2z_iz_i'$ | **효율적 2단계 GMM** (이분산에도 효율적) |

과대식별($L > K$)이면 남는 적률조건으로 모형을 검정할 수 있다.

$$
J = n\,\bar g(\hat\beta)'\,\hat S^{-1}\,\bar g(\hat\beta) \;\xrightarrow{d}\; \chi^2_{L-K}\quad(H_0: \text{모든 적률조건이 성립})
$$

⚠️ J 검정은 "도구들이 **서로** 일관된가"를 볼 뿐이다. 모든 도구가 같은 방향으로 오염되었다면 잡아내지 못한다.

## 💻 Julia 예제

위 개념을 표준 라이브러리만으로 구현하고 실행한 결과다. 데이터는 시드를 고정한 시뮬레이션이라 같은 결과를 재현할 수 있다(Julia 1.12).

```julia
using Random, Statistics, LinearAlgebra, Printf
rng = Xoshiro(10)
n = 5_000
ability = randn(rng, n)                          # 관측되지 않는 능력
z1 = Float64.(rand(rng, n) .< 0.5)               # 도구변수 1: 근처에 대학이 있는가
z2 = randn(rng, n)                               # 도구변수 2: 학자금 지원 정도
educ = 12 .+ 1.0 .* z1 .+ 0.5 .* z2 .+ 1.5 .* ability .+ randn(rng, n)
logw = 1 .+ 0.08 .* educ .+ 0.2 .* ability .+ 0.3 .* randn(rng, n)   # 참 교육 수익률 = 0.08
X = hcat(ones(n), educ); Z = hcat(ones(n), z1, z2); y = logw
# ---- 1) OLS는 능력 편향 때문에 수익률을 과대추정한다
b_ols = X \ y
# ---- 2) 2SLS를 n×n 투영행렬 없이 계산: X̂ = Z (Z\X)
Xhat = Z * (Z \ X)
b_2sls = Xhat \ y
e = y - X * b_2sls                               # 잔차는 원래 X로 계산해야 한다
se_2sls = sqrt.(diag(sum(abs2, e)/(n - 2) .* inv(Xhat'Xhat)))
e_wrong = y - Xhat * b_2sls                      # 흔한 실수: 2단계 회귀의 잔차를 그대로 사용
se_wrong = sqrt.(diag(sum(abs2, e_wrong)/(n - 2) .* inv(Xhat'Xhat)))
@printf("교육 수익률: OLS %.4f, 2SLS %.4f (참값 0.08)\n", b_ols[2], b_2sls[2])
@printf("2SLS 표준오차: 올바른 계산 %.4f, 2단계 잔차를 쓴 계산 %.4f\n", se_2sls[2], se_wrong[2])
# ---- 3) 1단계 F 통계량으로 약한 도구변수 진단
function first_stage_F(xend, Z)
    g = Z \ xend; r1 = sum(abs2, xend - Z*g)
    r0 = sum(abs2, xend .- mean(xend)); q = size(Z, 2) - 1
    ((r0 - r1) / q) / (r1 / (length(xend) - size(Z, 2)))
end
@printf("1단계 F = %.1f\n", first_stage_F(educ, Z))
educ_w = 12 .+ 0.03 .* z1 .+ 1.5 .* ability .+ randn(rng, n)
y_w = 1 .+ 0.08 .* educ_w .+ 0.2 .* ability .+ 0.3 .* randn(rng, n)
Zw = hcat(ones(n), z1); Xw = hcat(ones(n), educ_w)
b_w = (Zw * (Zw \ Xw)) \ y_w
@printf("약한 도구변수: 1단계 F = %.1f, 2SLS 추정치 %.3f (참값 0.08)\n", first_stage_F(educ_w, Zw), b_w[2])
# ---- 4) 효율적 2단계 GMM과 Hansen J 검정 (도구 2개, 내생변수 1개 → 과대식별 1)
W1 = inv(Z'Z / n)
gmm(W) = (X' * Z * W * Z' * X) \ (X' * Z * W * Z' * y)
b1 = gmm(W1)
u = y - X*b1
S = (Z .* u)' * (Z .* u) / n
b2 = gmm(inv(S))
gbar = Z' * (y - X*b2) / n
J = n * gbar' * inv(S) * gbar
@printf("2단계 GMM 수익률 %.4f, Hansen J = %.3f (자유도 1, 5%% 임계값 3.84)\n", b2[2], J)
```

실행 결과:

```
교육 수익률: OLS 0.1607, 2SLS 0.0820 (참값 0.08)
2SLS 표준오차: 올바른 계산 0.0070, 2단계 잔차를 쓴 계산 0.0087
1단계 F = 400.6
약한 도구변수: 1단계 F = 0.2, 2SLS 추정치 0.529 (참값 0.08)
2단계 GMM 수익률 0.0820, Hansen J = 0.022 (자유도 1, 5% 임계값 3.84)
```

- 능력이 교육과 임금 모두에 영향을 주므로 OLS는 교육 수익률을 두 배 가까이(0.161) 과대추정한다. 2SLS는 참값 0.08에 가까운 0.082를 준다.
- 2단계 회귀의 잔차로 표준오차를 계산하면 틀린 값이 나온다. 잔차는 반드시 원래 $X$로 계산해야 한다.
- 1단계 F가 400이면 강한 도구다. 반면 F가 0.2인 약한 도구로 추정하면 0.529처럼 크게 빗나간다. 경험칙은 F > 10이다.
- 도구가 2개(과대식별)라 Hansen J 검정을 할 수 있다. J = 0.022로 임계값 3.84보다 훨씬 작아, 도구변수 조건을 기각할 근거가 없다.

---

이전 장 ← [08. 비모수 추정](../08_nonparametric/) · 다음 장 → [10. 정규화 회귀](../10_regularization/)
