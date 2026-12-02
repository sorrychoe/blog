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

---

이전 장 ← [02. 몬테카를로](../02_monte_carlo/) · 다음 장 → [04. 최대우도와 뉴턴법](../04_mle_newton/)
