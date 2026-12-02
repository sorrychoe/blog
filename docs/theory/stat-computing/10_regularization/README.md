# 10. 정규화 회귀: Ridge와 Lasso (좌표하강법)

> 변수가 50개, 표본이 100개. OLS는 계산은 되지만 잡음까지 열심히 맞추느라 새 데이터에서는 엉망이 된다.
> **"계수를 일부러 0 쪽으로 끌어당기면"** 약간의 편향을 감수하는 대신 분산이 크게 준다.
> 머신러닝과 고차원 계량경제학(Double/Debiased ML, post-Lasso 등)의 출발점이 되는 장이다.

## 🎯 이 장에서 배우는 것

- Ridge: 닫힌 해와 수축(shrinkage)의 의미
- Lasso: 왜 계수가 **정확히 0**이 되는가 (soft thresholding)
- 🔢 **좌표하강법**과 잔차 갱신 트릭
- 🔢 **λ 경로**와 warm start
- 볼록 최적화의 **KKT 조건**으로 해를 검증하기
- **K-겹 교차검증**으로 λ 고르기
- 🚀 희소 신호 복원: OLS vs Ridge vs Lasso

---

## 📖 개념 정리

### 1. 편향–분산 트레이드오프, 다시

$$
E[(y_0 - \hat f(x_0))^2] = \underbrace{\sigma^2}_{\text{줄일 수 없음}} + \underbrace{\text{Bias}^2}_{\text{정규화하면 }\uparrow} + \underbrace{\text{Var}}_{\text{정규화하면 }\downarrow\downarrow}
$$

OLS는 불편추정량이지만, $p/n$이 크면 분산이 폭발한다. 정규화는 편향을 조금 주고 분산을 크게 줄이는 거래이다.

### 2. Ridge와 Lasso

이 장은 glmnet과 같은 규약을 쓴다. ($X$는 표준화, $y$는 중심화, 절편 없음)

| | 목적함수 | 해 |
|---|---|---|
| **Ridge** | $\frac{1}{2n}\|y - X\beta\|^2 + \frac{\lambda}{2}\|\beta\|_2^2$ | $(X'X/n + \lambda I)^{-1}X'y/n$ (닫힌 해) |
| **Lasso** | $\frac{1}{2n}\|y - X\beta\|^2 + \lambda\|\beta\|_1$ | 닫힌 해 없음 → **좌표하강법** |

**왜 표준화할까?** 벌점이 계수의 크기에 매겨지는데, 변수의 단위(원 vs 만원)에 따라 계수의 크기가 달라지기 때문이다.

**기하학적 직관: 왜 Lasso만 0을 만들까?**

벌점 문제는 "$\|\beta\| \le t$라는 영역 안에서 RSS를 최소화"하는 문제와 같다. 2차원에서 그려 보면

- Ridge의 제약 영역 $\beta_1^2 + \beta_2^2 \le t$는 **원**이다. 매끄러워서 RSS의 타원 등고선과 축 위에서 만날 일이 거의 없다. 그래서 계수가 작아지기만 하고 0이 되지는 않는다.
- Lasso의 제약 영역 $|\beta_1| + |\beta_2| \le t$는 **마름모**이다. 뾰족한 꼭짓점이 축 위에 있어서 타원이 꼭짓점에 먼저 닿기 쉽다. 꼭짓점에서는 한 계수가 **정확히 0**이다.

차원이 높아질수록 꼭짓점과 모서리가 많아져서 이 효과가 더 강해진다.

### 3. Soft Thresholding

변수가 하나뿐(또는 설계가 직교 $X'X/n = I$)이면 Lasso 해는 닫힌 형태이다.

$$
\hat\beta_j = S\!\left(\tfrac1n x_j'y,\;\lambda\right),\qquad S(z,\gamma) = \text{sign}(z)\,(|z| - \gamma)_+
$$

```
 S(z, γ)
    │        ╱
    │       ╱
 ───┼──━━━━╱───── z     ← [-γ, γ] 구간은 정확히 0 (이게 변수 선택!)
   ╱━━━━━━
  ╱ │
```

### 4. 🔢 수치해석 포인트: 좌표하강법

다변수 문제를 **한 번에 하나의 좌표만** 최적화하는 걸 반복해서 푼다. 다른 $\beta_k$를 고정하면 $\beta_j$에 대한 문제는 위의 1변수 문제가 되니까

$$
\rho_j = \frac1n x_j'\underbrace{(y - X\beta + x_j\beta_j)}_{\text{부분잔차}} = \frac1n x_j'r + \beta_j,\qquad \beta_j \leftarrow S(\rho_j, \lambda)
$$

- **잔차 갱신 트릭**: $\beta_j$가 $\delta$만큼 변하면 $r \leftarrow r - \delta\,x_j$. 매번 $y - X\beta$를 새로 계산하는 것($O(np)$)보다 훨씬 싸요($O(n)$).
- **왜 수렴할까?** 목적함수가 볼록이고, 미분 불가능한 부분 $\|\beta\|_1$이 좌표별로 분리된다 → 좌표하강법의 수렴이 보장된다 (Tseng, 2001).
- **Warm start**: $\lambda$를 큰 값부터 조금씩 줄이면서, 직전 해를 다음 시작점으로 쓰면 각 $\lambda$에서 몇 바퀴 만에 수렴한다.
- $\lambda_{\max} = \max_j |x_j'y|/n$ 이상이면 $\hat\beta = 0$이라서, 경로는 보통 $\lambda_{\max}$에서 $0.001\lambda_{\max}$까지 로그 등간격으로 잡는다.

### 5. KKT 조건: 내 해가 맞는지 확인하는 법

Lasso 해 $\hat\beta$는 다음을 만족해야 한다 ($g_j = \frac1n x_j'(y - X\hat\beta)$).

$$
\begin{cases} g_j = \lambda\,\text{sign}(\hat\beta_j) & \hat\beta_j \ne 0 \\ |g_j| \le \lambda & \hat\beta_j = 0 \end{cases}
$$

"선택된 변수는 잔차와의 상관이 정확히 $\pm\lambda$, 선택 안 된 변수는 $\lambda$ 이하"라는 뜻이다. 정답 패키지 없이도 해를 검증할 수 있는 강력한 도구이다.

### 6. 교차검증으로 λ 고르기

```
데이터를 K조각으로:  [1][2][3][4][5]
k=1:  검증=[1]  훈련=[2][3][4][5]  → 각 λ의 MSE
k=2:  검증=[2]  훈련=[1][3][4][5]  → 각 λ의 MSE
...
CV(λ) = 평균 MSE → 최소인 λ 선택
```

⚠️ 테스트 데이터를 변환할 때는 **훈련 데이터의 평균과 표준편차**를 써야 한다. 테스트 데이터의 통계량을 쓰면 정보가 새어 나가요(data leakage).

---

이전 장 ← [09. 도구변수와 GMM](../09_iv_gmm/) · 🎉 마지막 장이다!
