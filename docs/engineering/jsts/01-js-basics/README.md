# 01. JavaScript 핵심 문법: 변수, 타입, 함수, 클로저, this

> 다른 언어(Java, Python, Go 등)를 이미 안다는 전제로, **JavaScript 만의 특이한 점**에 집중한다.
> `if`, `for`, `while` 같은 제어문은 C 계열 언어와 같으니 생략한다.

예제 실행: `node 01-js-basics/examples.js`

---

## 1. 변수 선언: `const` > `let` >>> `var`

```js
const PI = 3.14;    // 재할당 불가 (가장 먼저 고려)
let count = 0;      // 재할당 가능
var old = 'legacy'; // 쓰지 말 것
```

**규칙: 기본은 `const`, 값을 바꿔야 할 때만 `let`, `var` 는 쓰지 않는다.**

### `const` 는 "불변"이 아니다

`const` 는 *변수가 다른 값을 가리키지 못하게* 할 뿐, 가리키는 객체 내부는 바꿀 수 있다. Java 의 `final` 과 같다.

```js
const user = { name: 'kim' };
user.name = 'lee';   // ✅ OK — 객체 내부 수정
user = {};           // ❌ TypeError — 재할당
```

### `var` 를 쓰면 안 되는 이유

| | `var` | `let` / `const` |
|---|---|---|
| 스코프 | **함수** 스코프 | **블록** `{}` 스코프 |
| 선언 전 접근 | `undefined` (에러 안 남!) | `ReferenceError` (TDZ) |
| 같은 이름 재선언 | 가능 | 불가 |

```js
if (true) { var a = 1; let b = 2; }
console.log(a); // 1   ← 블록 밖으로 새어나옴
console.log(b); // ReferenceError
```

> **호이스팅(hoisting)**: JS 엔진은 코드를 실행하기 전에 선언을 먼저 훑어서 스코프 맨 위로 "끌어올린" 것처럼 처리한다. `var` 는 `undefined` 로 초기화되어 끌어올려지고, `let/const` 는 끌어올려지긴 하지만 선언문에 도달하기 전까지 접근하면 에러가 나는 구간(**TDZ**, Temporal Dead Zone)에 있다.

---

## 2. 타입: 동적 타입 + 약한 타입

JS 의 타입은 **원시 타입 7개 + 객체** 이다.

| 타입 | 예 | 비고 |
|---|---|---|
| `number` | `42`, `3.14`, `NaN`, `Infinity` | 정수/실수 구분 없음. 전부 64비트 부동소수점 |
| `bigint` | `9007199254740993n` | 큰 정수 (DB 의 BIGINT id 등) |
| `string` | `'a'`, `"a"`, `` `a${x}` `` | 불변 |
| `boolean` | `true`, `false` | |
| `undefined` | `undefined` | "값이 할당되지 않음" |
| `null` | `null` | "의도적으로 값이 없음" |
| `symbol` | `Symbol('id')` | 고유한 키 (자주 안 씀) |
| `object` | `{}`, `[]`, 함수, `Date`, `Map` ... | 원시 타입 외 전부 |

### 주의할 점

```js
0.1 + 0.2 === 0.3          // false! (부동소수점) → 돈 계산은 정수(원 단위)나 라이브러리로
Number.MAX_SAFE_INTEGER    // 9007199254740991. 이보다 큰 id 는 정밀도가 깨진다 → bigint 나 문자열로
typeof null                // 'object'  ← 언어 초창기 버그가 굳어진 것
typeof []                  // 'object'  → 배열 판별은 Array.isArray([])
typeof function () {}      // 'function'
```

### `undefined` vs `null`

둘 다 "값이 없다" 지만, 실무에서는 대략 이렇게 구분한다.

- `undefined`: 언어가 주는 기본값 (초기화 안 한 변수, 없는 속성, 반환값 없는 함수)
- `null`: 개발자가 "비어 있음"을 명시할 때 (예: DB 의 NULL 컬럼)

---

## 3. 동등 비교와 truthy/falsy

### `===` 만 쓰자

`==` 는 비교 전에 **암묵적 형 변환**을 한다. 규칙이 복잡해서 버그의 온상이다.

```js
0 == ''          // true
'1' == 1         // true
null == undefined // true
[] == false      // true  🤯

0 === ''         // false  ← === 는 타입까지 비교
```

> 유일하게 `==` 를 쓰는 관용구: `x == null` (null 과 undefined 를 동시에 검사). 하지만 아래 `??` 가 있어 이것도 잘 안 쓴다.

### falsy 값은 딱 8개

`false`, `0`, `-0`, `0n`, `''`, `null`, `undefined`, `NaN` — 나머지는 전부 truthy 이다. **빈 배열 `[]` 과 빈 객체 `{}` 도 truthy** 이다 (Python 과 다름!).

### `||` vs `??` — 기본값 지정

```js
const port = config.port || 3000;  // port 가 0 이면 3000 이 됨 ❌
const port = config.port ?? 3000;  // null/undefined 일 때만 3000 ✅
```

`??` (nullish coalescing) 는 `null`, `undefined` 일 때만 오른쪽 값을 쓴다. **기본값에는 `??` 를 쓰자.**

### 옵셔널 체이닝 `?.`

```js
const city = user?.address?.city;   // 중간에 null/undefined 가 있으면 undefined 반환
const len = list?.length ?? 0;
callback?.();                        // 함수가 있을 때만 호출
```

---

## 4. 함수: 일급 객체, 세 가지 작성법

JS 함수는 **값**이다. 변수에 담고, 인자로 넘기고, 반환할 수 있다.

```js
// 1) 함수 선언문 — 호이스팅되어 선언 전에 호출 가능
function add(a, b) { return a + b; }

// 2) 함수 표현식
const sub = function (a, b) { return a - b; };

// 3) 화살표 함수 — 가장 많이 씀. 본문이 식 하나면 return 생략
const mul = (a, b) => a * b;
const toObj = (x) => ({ value: x });  // 객체를 반환할 땐 괄호로 감싸야 함
```

### 매개변수

```js
function greet(name = '손님', ...rest) {  // 기본값, 나머지 매개변수
  console.log(name, rest);
}
greet();                 // '손님' []
greet('kim', 1, 2);      // 'kim' [1, 2]
greet(undefined, 1);     // '손님' [1]  ← undefined 를 넘기면 기본값 사용

// 인자 개수를 검사하지 않는다! 부족하면 undefined, 넘치면 무시
add(1);          // NaN (1 + undefined)
add(1, 2, 3);    // 3
```

> 이름 있는 인자처럼 쓰고 싶다면 객체를 받는 패턴을 쓴다: `function connect({ host, port = 5432 }) {}` → `connect({ host: 'db' })`. (구조 분해는 02장에서)

---

## 5. 스코프와 클로저 ⭐

**클로저(closure)** 는 "함수가 자신이 *정의된* 곳의 변수를 기억하는 것" 이다. JS 에서 가장 중요한 개념 중 하나이다.

```js
function createCounter() {
  let count = 0;              // 이 변수는 createCounter 가 끝나도 사라지지 않는다
  return {
    increment: () => ++count, // count 를 "캡처"
    get: () => count,
  };
}

const c1 = createCounter();
const c2 = createCounter();
c1.increment(); c1.increment();
c1.get(); // 2
c2.get(); // 0  ← 호출할 때마다 독립된 count 가 생긴다
c1.count; // undefined ← 외부에서 접근 불가 = private
```

Java 라면 `private int count` 필드로 만들 것을, JS 는 함수와 클로저만으로 만들 수 있다. 실무에서 클로저는 다음에 쓰인다.

- **정보 은닉** (위 예제)
- **함수 팩토리**: `const add10 = makeAdder(10)`
- **콜백/이벤트 핸들러**가 주변 변수를 참조할 때 (거의 모든 비동기 코드)
- **캐싱(memoize)**, **once**, **debounce** 같은 고차 함수

### 고전적인 클로저 함정

```js
for (var i = 0; i < 3; i++) setTimeout(() => console.log(i)); // 3 3 3
for (let i = 0; i < 3; i++) setTimeout(() => console.log(i)); // 0 1 2
```

`var` 는 함수 스코프라 세 콜백이 **같은 `i` 하나**를 공유한다. `let` 은 반복마다 새 바인딩을 만들어 각 콜백이 자기만의 `i` 를 캡처한다.

---

## 6. `this` — 호출 방식이 결정한다

Java/Python 의 `this`/`self` 는 항상 그 객체이다. JS 의 `this` 는 **함수가 어떻게 호출되었는지**에 따라 달라진다.

| 호출 방식 | `this` |
|---|---|
| `obj.method()` | `obj` |
| `fn()` (그냥 호출) | `undefined` (strict mode / ES 모듈) |
| `new Fn()` | 새로 만들어진 객체 |
| `fn.call(x)`, `fn.apply(x)`, `fn.bind(x)` | `x` |
| **화살표 함수** | 자신의 `this` 가 없음 → **정의된 곳의 `this`** 를 그대로 사용 |

```js
const user = {
  name: 'kim',
  hello() { return this.name; },
};
user.hello();            // 'kim'
const f = user.hello;
f();                     // TypeError: Cannot read properties of undefined
                         // ← 메서드를 변수에 꺼내면 this 가 사라진다!
const bound = user.hello.bind(user);
bound();                 // 'kim'
```

화살표 함수는 콜백 안에서 바깥 `this` 를 유지할 때 유용하다.

```js
class Timer {
  seconds = 0;
  start() {
    setInterval(() => this.seconds++, 1000);         // ✅ 화살표: Timer 의 this
    // setInterval(function () { this.seconds++ });  // ❌ this 가 Timer 가 아님
  }
}
```

> **실무 팁**: 객체의 메서드는 일반 메서드 문법(`hello() {}`)으로, 콜백은 화살표 함수로 작성하면 `this` 문제의 대부분을 피할 수 있다.
