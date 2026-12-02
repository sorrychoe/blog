# 02. 객체, 배열, 클래스

> 백엔드 코드의 대부분은 "JSON 을 받아서 → 가공하고 → JSON 으로 돌려주는" 일이다.
> 이 장에서는 그 가공에 쓰는 도구인 **객체·배열 문법과 배열 메서드**, 그리고 **클래스**를 다룬다.

예제 실행: `node 02-objects-arrays/examples.js`

---

## 1. 객체 리터럴

JS 객체는 **키-값 쌍의 모음**이다. Python 의 dict, Java 의 Map 과 비슷하지만 클래스 없이 바로 만들 수 있다.

```js
const name = 'kim';
const key = 'role';

const user = {
  name,                 // 단축 속성: name: name 과 같다
  age: 30,
  [key]: 'admin',       // 계산된 키: role: 'admin'
  'favorite-food': '김치', // 식별자로 못 쓰는 키는 따옴표
  greet() {             // 메서드 단축 문법
    return `안녕, ${this.name}`;
  },
};

user.age;               // 점 표기법
user['favorite-food'];  // 대괄호 표기법 (동적 키나 특수문자 키)
delete user.age;        // 속성 삭제
'name' in user;         // true — 속성 존재 확인
```

---

## 2. 구조 분해 할당 (Destructuring) ⭐

객체나 배열에서 값을 꺼내 변수에 담는 문법이다. **실무 코드에서 정말 많이 쓴다.**

```js
// 객체 구조 분해
const { name, age } = user;
const { name: userName } = user;              // 다른 이름으로
const { role = 'guest' } = user;              // 기본값 (undefined 일 때)
const { address: { city } = {} } = user;      // 중첩 + 기본값

// 배열 구조 분해 — 순서대로
const [first, second] = [10, 20, 30];
const [, , third] = [10, 20, 30];             // 건너뛰기
let a = 1, b = 2;
[a, b] = [b, a];                              // swap

// 함수 매개변수에서 바로 — "이름 있는 인자" 패턴
function createUser({ name, role = 'user', active = true }) {
  return { name, role, active };
}
createUser({ name: 'kim' });

// 반복문에서
for (const [key, value] of Object.entries(user)) { /* ... */ }
```

---

## 3. 스프레드(`...`)와 나머지(`...`)

같은 `...` 이지만 위치에 따라 의미가 반대이다.

- **스프레드**: 펼친다 (오른쪽, 값을 만들 때)
- **나머지(rest)**: 모은다 (왼쪽, 변수를 받을 때)

```js
// 스프레드: 복사 & 병합
const merged = { ...defaults, ...options };    // 뒤에 오는 값이 덮어씀
const updated = { ...user, age: 31 };          // 원본은 그대로, 일부만 바꾼 새 객체
const all = [...arr1, ...arr2];
Math.max(...[1, 5, 3]);                        // 배열을 인자로 펼치기

// 나머지: 일부를 빼고 나머지를 모으기
const { password, ...safeUser } = user;        // password 를 뺀 객체 — API 응답에서 자주 씀!
const [head, ...tail] = [1, 2, 3];             // head=1, tail=[2, 3]
```

### ⚠️ 스프레드는 얕은 복사(shallow copy)

```js
const original = { name: 'kim', tags: ['a'] };
const copy = { ...original };
copy.tags.push('b');
original.tags;  // ['a', 'b']  ← 중첩된 배열은 같은 것을 공유!

const deep = structuredClone(original);  // 깊은 복사 (내장 함수)
```

---

## 4. 불변성(Immutability)과 배열 메서드 ⭐

함수가 인자로 받은 객체/배열을 **직접 수정하지 않고 새 값을 반환**하면 버그가 크게 줄어든다. 특히 같은 데이터를 여러 곳에서 참조하는 서버 코드에서 중요하다.

### 원본을 바꾸는 메서드 vs 새 배열을 반환하는 메서드

| 원본 변경 ❌ | 새 배열 반환 ✅ (ES2023+) |
|---|---|
| `push`, `pop`, `shift`, `unshift` | `[...arr, x]`, `arr.slice(...)` |
| `sort()` | `toSorted()` |
| `reverse()` | `toReversed()` |
| `splice()` | `toSpliced()` |
| `arr[i] = x` | `arr.with(i, x)` |

### 핵심 배열 메서드

```js
const users = [
  { name: 'kim', age: 30, active: true },
  { name: 'lee', age: 25, active: false },
  { name: 'park', age: 35, active: true },
];

users.map((u) => u.name);                 // ['kim', 'lee', 'park']      변환
users.filter((u) => u.active);            // [kim, park]                  거르기
users.find((u) => u.age > 28);            // kim (첫 번째 하나, 없으면 undefined)
users.findIndex((u) => u.name === 'lee'); // 1
users.some((u) => u.age > 30);            // true  — 하나라도?
users.every((u) => u.age > 20);           // true  — 전부?
users.reduce((sum, u) => sum + u.age, 0); // 90    — 하나의 값으로 접기
[[1, 2], [3]].flat();                     // [1, 2, 3]
users.flatMap((u) => [u.name, u.age]);    // map 후 flat
users.toSorted((a, b) => a.age - b.age);  // 나이 오름차순 새 배열
users.includes(x);                        // 포함 여부 (=== 비교)
```

메서드 체이닝으로 SQL 처럼 데이터를 가공할 수 있다.

```js
// SELECT name FROM users WHERE active ORDER BY age DESC
users
  .filter((u) => u.active)
  .toSorted((a, b) => b.age - a.age)
  .map((u) => u.name);
```

### `reduce` 이해하기

`reduce` 는 배열을 순회하며 **누적값(accumulator)** 을 갱신해 최종 값 하나를 만든다.

```js
// 그룹핑: { true: [...], false: [...] }
const byActive = users.reduce((groups, user) => {
  const key = user.active;
  (groups[key] ??= []).push(user);   // ??= : 없으면 [] 를 넣고, 그 배열에 push
  return groups;                     // 반드시 누적값을 반환!
}, {});                              // ← 초깃값

// Node 21+ 에는 내장 함수도 있다
Object.groupBy(users, (u) => (u.active ? 'active' : 'inactive'));
```

> **`sort` 의 함정**: 비교 함수 없이 `[10, 9, 1].sort()` 하면 **문자열로 비교**해서 `[1, 10, 9]` 가 된다. 숫자는 항상 `(a, b) => a - b` 를 넘기자.

---

## 5. 객체 다루기: `Object.*` 와 `Map`, `Set`

```js
Object.keys(user);     // ['name', 'age']
Object.values(user);   // ['kim', 30]
Object.entries(user);  // [['name', 'kim'], ['age', 30]]
Object.fromEntries([['a', 1]]);  // { a: 1 }

// entries → 배열 메서드 → fromEntries 패턴: 객체의 값을 일괄 변환
const prices = { apple: 1000, banana: 500 };
Object.fromEntries(Object.entries(prices).map(([k, v]) => [k, v * 1.1]));
```

### 객체 대신 `Map` / `Set` 을 쓸 때

| | 일반 객체 `{}` | `Map` |
|---|---|---|
| 키 타입 | 문자열/심볼만 (숫자는 문자열로 변환) | **아무 값이나** (객체도 가능) |
| 크기 | `Object.keys(o).length` | `map.size` |
| 순회 | `Object.entries` 필요 | 바로 `for...of` |
| 용도 | 고정된 구조의 레코드, JSON | 동적인 키-값 저장소, 캐시 |

```js
const cache = new Map();
cache.set(1, 'one').set('1', 'string one');  // 1 과 '1' 은 다른 키
cache.get(1);      // 'one'
cache.has(2);      // false

const unique = [...new Set([1, 2, 2, 3])];   // [1, 2, 3] 중복 제거
```

---

## 6. 클래스

ES2015 부터 Java 와 비슷한 `class` 문법이 있다. (내부적으로는 아래 7절의 프로토타입으로 동작한다)

```js
class Account {
  static #count = 0;           // static private 필드
  #balance = 0;                // private 필드: 클래스 밖에서 접근 불가 (언어 차원에서 보장)
  owner;                       // public 필드

  constructor(owner) {
    this.owner = owner;
    Account.#count++;
  }

  deposit(amount) {            // 메서드
    this.#balance += amount;
    return this;               // this 를 반환하면 체이닝 가능
  }

  get balance() {              // getter: account.balance 로 읽음 (괄호 없음)
    return this.#balance;
  }

  static get count() {         // Account.count
    return Account.#count;
  }
}

class SavingsAccount extends Account {
  constructor(owner, rate) {
    super(owner);              // 부모 생성자 호출 (this 쓰기 전에 필수)
    this.rate = rate;
  }

  addInterest() {
    return this.deposit(this.balance * this.rate);
  }
}

const acc = new SavingsAccount('kim', 0.1).deposit(1000).addInterest();
acc.balance;     // 1100
acc.#balance;    // SyntaxError
```

> **`#private` vs `_private`**: 예전 코드에서 보이는 `_balance` 는 "건드리지 말아 주세요" 라는 관례일 뿐 실제로 접근이 가능하다. `#` 는 진짜 private 이다.

> **클래스 vs 클로저**: 01장의 클로저 방식도 private 상태를 만들 수 있다. 인스턴스를 많이 만들거나 상속이 필요하면 클래스, 간단한 팩토리라면 클로저가 가볍다. 실무에선 둘 다 흔히 보인다.

---

## 7. 프로토타입 (알고만 있으면 되는 수준)

JS 객체는 숨겨진 링크(`[[Prototype]]`)로 다른 객체를 가리키고, 속성을 못 찾으면 그 객체에서 찾는다. 이것을 **프로토타입 체인**이라고 한다. `class` 의 메서드는 사실 `Account.prototype` 객체에 저장되어 모든 인스턴스가 공유한다.

```js
acc.hasOwnProperty('owner');           // true  — 인스턴스 자신의 속성
'deposit' in acc;                       // true  — 프로토타입 체인 어딘가에 있음
Object.getPrototypeOf(acc) === SavingsAccount.prototype; // true
```

직접 프로토타입을 조작할 일은 거의 없지만, 에러 메시지나 디버거에서 `prototype` 이 보일 때 당황하지 않을 정도면 충분하다.

---

## 8. JSON

```js
const json = JSON.stringify({ name: 'kim', at: new Date(0) });
// '{"name":"kim","at":"1970-01-01T00:00:00.000Z"}'  ← Date 는 ISO 문자열로
JSON.stringify(obj, null, 2);         // 들여쓰기 2칸 (디버깅용)
JSON.parse(json);                      // 잘못된 문자열이면 SyntaxError 를 던짐
```

`JSON.stringify` 는 `undefined`, 함수, 심볼 값을 가진 속성을 **조용히 빼버리고**, `Map`/`Set` 은 `{}` 로 만든다. 응답이 이상하면 의심해 보자.
