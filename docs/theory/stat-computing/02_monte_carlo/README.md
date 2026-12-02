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

---

이전 장 ← [01. 난수 생성](../01_random_variate_generation/) · 다음 장 → [03. OLS와 선형대수](../03_ols_linear_algebra/)
