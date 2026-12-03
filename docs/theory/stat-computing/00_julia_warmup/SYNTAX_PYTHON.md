# Python 사용자를 위한 Julia 문법 대응표

- [00. Julia 워밍업](README.md)의 R 대응표를 Python(NumPy) 기준으로 다시 정리한 것이다.

- Python에서 넘어오면 **인덱스가 1부터 시작한다는 점**과 **슬라이스의 끝 번호가 포함된다는 점**에서 가장 많이 헷갈린다.

## 기본 대응표

| 하고 싶은 것 | Python (NumPy) | Julia |
|---|---|---|
| 패키지 불러오기 | `import numpy as np` | `using Statistics, LinearAlgebra` |
| 벡터 만들기 | `np.array([1, 2, 3])` | `[1, 2, 3]` |
| 행렬 만들기 | `np.array([[1, 3, 5], [2, 4, 6]])` | `[1 3 5; 2 4 6]` |
| 0으로 채운 배열 | `np.zeros((n, p))` | `zeros(n, p)` |
| 등간격 수열 | `np.linspace(0, 1, 11)` | `range(0, 1; length=11)` |
| 정수 범위 | `range(1, 11)` (끝 미포함) | `1:10` (끝 포함) |
| 크기 | `X.shape` | `size(X)` |
| 원소 개수 | `len(x)`, `X.size` | `length(x)` |
| 원소별 연산 | `x ** 2`, `np.exp(x)` | `x .^ 2`, `exp.(x)` |
| 행렬곱 | `X @ b` | `X * b` |
| 전치 | `X.T` | `X'` |
| 연립방정식 풀기 | `np.linalg.solve(A, b)` | `A \ b` |
| 최소제곱 | `np.linalg.lstsq(X, y)` | `X \ y` (QR 기반) |
| 역행렬 | `np.linalg.inv(A)` | `inv(A)` |
| 열 평균 | `X.mean(axis=0)` | `mean(X; dims=1)` |
| 행 합 | `X.sum(axis=1)` | `sum(X; dims=2)` |
| 표본분산 ($n-1$) | `np.var(x, ddof=1)` | `var(x)` (기본값이 $n-1$) |
| 첫 원소 | `x[0]` | `x[1]` |
| 마지막 원소 | `x[-1]` | `x[end]` |
| 앞에서 3개 | `x[:3]` | `x[1:3]` |
| 행렬의 $j$번째 열 | `X[:, j]` | `X[:, j]` ($j$는 1부터) |
| 조건으로 고르기 | `x[x > 0]` | `x[x .> 0]` |
| 리스트 컴프리헨션 | `[f(i) for i in range(n)]` | `[f(i) for i in 1:n]` |
| 함수 정의 | `def f(x): return x**2` | `f(x) = x^2` |
| 익명 함수 | `lambda x: x**2` | `x -> x^2` |
| 문자열 포매팅 | `f"mean = {m:.3f}"` | `"mean = $(round(m; digits=3))"` |
| 난수 생성기 | `rng = np.random.default_rng(42)` | `rng = Xoshiro(42)` |
| 표준정규 난수 | `rng.standard_normal(5)` | `randn(rng, 5)` |
| 균등 난수 | `rng.random(3)` | `rand(rng, 3)` |
| 지수 난수 (평균 1) | `rng.exponential(1, 3)` | `randexp(rng, 3)` |
| 복원추출 | `rng.choice(x, n, replace=True)` | `rand(rng, x, n)` |

## 자주 헷갈리는 점

### 인덱스와 슬라이스

- 인덱스는 1부터 시작하고, 슬라이스 `a:b`는 끝 번호 `b`를 포함한다. 마지막 원소는 `end`로 가리킨다.

```julia
x = [10, 20, 30, 40]
x[1]      # 10        (Python의 x[0])
x[2:3]    # [20, 30]  (Python의 x[1:3])
x[end]    # 40        (Python의 x[-1])
```

### 메모리 배치

- NumPy의 기본 배치는 행 우선(C order)이지만, Julia는 R, Fortran과 같은 **열 우선**(column-major)이다.

- 따라서 이중 루프에서는 안쪽 루프가 행 번호여야 메모리를 순서대로 읽어 빠르다.

```julia
for j in 1:p, i in 1:n   # j가 바깥, i가 안쪽
    X[i, j] = ...
end
```

### 슬라이스는 복사본

- NumPy의 `X[:, 0]`은 원본을 가리키는 view이지만, Julia의 `X[:, 1]`은 새로 복사한 배열이다.

- 복사하지 않으려면 `@view X[:, 1]` 또는 `view(X, :, 1)`을 쓴다.

### 루프와 벡터화

- NumPy에서는 Python 루프가 느려서 대부분을 벡터화해야 한다. Julia는 컴파일되는 언어라 루프도 빠르므로, 알고리즘이 더 잘 읽히는 쪽을 고르면 된다.

- 루프의 속도를 제대로 내려면 코드를 전역 스코프가 아니라 함수 안에 둔다.

### 이름이 `!`로 끝나는 함수

- `sort!(x)`, `push!(v, 1)`처럼 이름이 `!`로 끝나는 함수는 인자를 직접 바꾼다는 관례이다.

- Python의 `x.sort()`와 `sorted(x)`의 차이가 Julia에서는 `sort!(x)`와 `sort(x)`의 차이이다.

### 나눗셈과 거듭제곱

- `/`는 항상 실수 나눗셈이고, 정수 나눗셈은 `÷` 또는 `div`를 쓴다. `^`는 XOR가 아니라 거듭제곱이다.

```julia
7 / 2     # 3.5   (Python과 같다)
7 ÷ 2     # 3     (Python의 7 // 2, div(7, 2)와 같다)
2^10      # 1024  (Python의 2 ** 10)
```

---

← [00. Julia 워밍업](README.md)
