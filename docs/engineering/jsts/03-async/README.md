# 03. 비동기 프로그래밍: 이벤트 루프, Promise, async/await

> Node.js 백엔드를 이해하는 데 **가장 중요한 장**이다.
> Java/Spring 처럼 "요청 하나당 스레드 하나" 모델에 익숙하다면, Node 의 동작 방식은 꽤 다르게 느껴질 것이다.

예제 실행: `node 03-async/examples.js`

---

## 1. 왜 비동기인가: 싱글 스레드 + 이벤트 루프

JavaScript 코드는 **하나의 스레드**에서 실행된다. 그런데 Node 서버는 어떻게 수천 개의 동시 요청을 처리할까?

비결은 **기다리는 동안 스레드를 붙잡지 않는 것**이다. DB 쿼리, 파일 읽기, HTTP 요청 같은 I/O 는 운영체제(또는 libuv 의 스레드 풀)에 맡기고, JS 스레드는 다른 일을 한다. I/O 가 끝나면 "이 콜백을 실행해 주세요" 라는 작업이 큐에 들어가고, **이벤트 루프**가 큐에서 꺼내 실행한다.

```
┌──────────────────────────┐
│     Call Stack (JS 실행)  │ ← 한 번에 하나만 실행
└────────────▲─────────────┘
             │ 스택이 비면 꺼내서 실행
┌────────────┴─────────────┐
│ Microtask Queue          │ ← Promise 콜백 (.then, await 이후). 항상 먼저!
├──────────────────────────┤
│ Task (Macrotask) Queue   │ ← setTimeout, I/O 완료 콜백
└────────────▲─────────────┘
             │ 완료되면 콜백을 큐에 넣음
┌────────────┴─────────────┐
│  OS / libuv (I/O, 타이머) │ ← 실제 대기는 여기서
└──────────────────────────┘
```

| | Java (전통적 Spring MVC) | Node.js |
|---|---|---|
| 동시성 모델 | 요청마다 스레드 | 싱글 스레드 + 이벤트 루프 |
| I/O 대기 중 | 스레드가 블로킹됨 | 스레드는 다른 요청 처리 |
| 잘하는 것 | CPU 집약 작업 | I/O 집약 작업 (API 서버, 프록시) |
| 주의할 것 | 스레드 수, 동기화(lock) | **이벤트 루프를 막는 코드** |

### ⚠️ 이벤트 루프를 막지 마라

스레드가 하나뿐이므로, 오래 걸리는 **동기** 코드는 서버 전체를 멈춘다.

```js
// 이 루프가 도는 3초 동안 서버는 다른 어떤 요청에도 응답하지 못한다
const end = Date.now() + 3000;
while (Date.now() < end) {}
```

`fs.readFileSync`, 거대한 `JSON.parse`, 복잡한 정규식, 무거운 암호화 연산 등이 대표적인 범인이다. 무거운 CPU 작업은 `worker_threads` 로 분리한다.

### 실행 순서 퀴즈

```js
console.log('1');
setTimeout(() => console.log('2'), 0);
Promise.resolve().then(() => console.log('3'));
console.log('4');
// 출력: 1 4 3 2
```

1. 동기 코드 `1`, `4` 가 먼저 실행된다.
2. 스택이 비면 **마이크로태스크(Promise)** `3` 이 실행된다.
3. 그 다음 **태스크(setTimeout)** `2` 가 실행된다. `setTimeout(fn, 0)` 이라도 "즉시"가 아니다.

---

## 2. 콜백 → Promise → async/await 의 진화

### 콜백 (옛날 방식)

Node 의 전통적인 API 는 **error-first 콜백**을 쓴다. 마지막 인자로 `(err, result) => {}` 를 받는다.

```js
import fs from 'node:fs';
fs.readFile('a.txt', 'utf8', (err, data) => {
  if (err) return console.error(err);
  console.log(data);
});
```

순차적인 작업이 이어지면 **콜백 지옥**이 된다.

```js
getUser(id, (err, user) => {
  getOrders(user, (err, orders) => {
    getItems(orders[0], (err, items) => {
      // 들여쓰기 지옥 + 매 단계마다 에러 처리
    });
  });
});
```

### Promise

**Promise 는 "미래에 완료될 값"을 나타내는 객체**이다. Java 의 `CompletableFuture`, Python 의 `asyncio.Future` 와 같은 개념이다. 세 가지 상태를 가진다.

- `pending` (대기) → `fulfilled` (성공, 값을 가짐) 또는 `rejected` (실패, 에러를 가짐)
- 한 번 정해진 상태는 바뀌지 않는다.

```js
// Promise 만들기 — 콜백 API 를 감쌀 때 주로 사용
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Promise 사용하기
fetchUser(1)
  .then((user) => fetchOrders(user))   // then 에서 Promise 를 반환하면 체이닝됨
  .then((orders) => console.log(orders))
  .catch((err) => console.error(err))  // 체인 어디서 실패하든 여기로
  .finally(() => console.log('끝'));   // 성공/실패 상관없이
```

> Node 의 대부분 API 는 Promise 버전이 있다: `import fs from 'node:fs/promises'`. 콜백 API 는 `util.promisify` 로 변환할 수 있다.

### async / await ⭐

`async/await` 는 Promise 를 **동기 코드처럼** 읽히게 해주는 문법이다. 실무에서는 거의 이것만 쓴다.

```js
async function getFirstOrderItems(userId) {
  try {
    const user = await fetchUser(userId);     // Promise 가 끝날 때까지 "이 함수만" 일시정지
    const orders = await fetchOrders(user);   // 스레드는 그동안 다른 일을 함
    return await fetchItems(orders[0]);
  } catch (err) {
    console.error('조회 실패', err);           // 동기 코드처럼 try/catch 로 에러 처리
    throw err;
  }
}
```

- `async` 함수는 **항상 Promise 를 반환**한다. `return 1` 은 `Promise<1>` 이 된다.
- `await` 는 Promise 가 settle 될 때까지 기다리고, fulfilled 면 값을, rejected 면 **에러를 throw** 한다.
- ES 모듈의 최상위에서는 `async` 함수 없이 `await` 를 쓸 수 있다 (top-level await).

---

## 3. 순차 vs 병렬 ⭐ (가장 흔한 성능 실수)

`await` 를 줄줄이 쓰면 **서로 관계없는 작업도 하나씩 기다린다.**

```js
// ❌ 순차 실행: 1초 + 1초 + 1초 = 3초
const user = await fetchUser(id);
const posts = await fetchPosts(id);
const stats = await fetchStats(id);

// ✅ 병렬 실행: max(1, 1, 1) = 1초
const [user, posts, stats] = await Promise.all([
  fetchUser(id),
  fetchPosts(id),
  fetchStats(id),
]);
```

Promise 는 **만들어지는 순간 이미 실행이 시작**된다. `await` 는 기다리는 시점을 정할 뿐이다. 그래서 먼저 Promise 들을 모두 만들고 나중에 한꺼번에 기다리면 병렬이 된다.

### 반복문에서

```js
// ❌ 순차: forEach 는 await 를 기다려주지도 않는다 (async 콜백을 무시함)
ids.forEach(async (id) => await save(id));  // 끝나기 전에 다음 줄로 넘어감!

// 순차가 필요하면 for...of
for (const id of ids) await save(id);

// 병렬이면 map + Promise.all
await Promise.all(ids.map((id) => save(id)));
```

> 단, 10,000 개를 `Promise.all` 로 한꺼번에 보내면 DB 커넥션이나 외부 API 가 버티지 못한다. **동시 실행 개수 제한**이 필요하다. `limit` 개의 워커가 공유 인덱스에서 다음 작업을 하나씩 꺼내 처리하는 워커 풀 패턴을 쓰거나 `p-limit` 같은 라이브러리를 사용한다.

### Promise 조합 함수

| 함수 | 결과 | 용도 |
|---|---|---|
| `Promise.all(ps)` | 모두 성공하면 결과 배열. **하나라도 실패하면 즉시 reject** | 모두 필요할 때 |
| `Promise.allSettled(ps)` | 항상 성공. `[{status, value \| reason}]` | 일부 실패해도 결과를 다 보고 싶을 때 |
| `Promise.race(ps)` | **가장 먼저 settle** 된 것의 결과 (성공이든 실패든) | 타임아웃 |
| `Promise.any(ps)` | 가장 먼저 **성공**한 것. 모두 실패하면 reject | 여러 미러 중 가장 빠른 곳 |

---

## 4. 에러 처리

### `return` vs `return await`

```js
async function load() {
  try {
    return fetchData();        // ❌ fetchData 가 reject 되어도 아래 catch 에 안 잡힌다
    return await fetchData();  // ✅ 여기서 기다리므로 reject 가 catch 로 간다
  } catch (err) {
    return fallback;
  }
}
```

`try` 블록 안에서는 `return await` 를 쓰자.

### 처리되지 않은 rejection

`await` 하지도 않고 `.catch` 도 붙이지 않은 Promise 가 reject 되면 Node 는 `unhandledRejection` 을 발생시키고 **기본적으로 프로세스를 종료**한다. Promise 를 만들었다면 반드시 누군가는 기다리거나 catch 해야 한다.

```js
saveLog(data);              // ❌ "fire and forget" — 실패하면 프로세스가 죽을 수 있다
saveLog(data).catch(console.error);  // ✅ 의도적으로 안 기다릴 땐 catch 라도
```

### 에러 객체

```js
throw new Error('메시지');          // 항상 Error 객체를 던질 것 (문자열 X → 스택 트레이스가 없음)
throw new Error('저장 실패', { cause: err });  // 원인 에러를 연결
class NotFoundError extends Error {
  constructor(message) {
    super(message);
    this.name = 'NotFoundError';
  }
}
```

---

## 5. 타이머와 취소

```js
const id = setTimeout(fn, 1000);  clearTimeout(id);
const iv = setInterval(fn, 1000); clearInterval(iv);

// Promise 버전 타이머 (Node 내장)
import { setTimeout as sleep } from 'node:timers/promises';
await sleep(100);

// AbortController: 진행 중인 작업 취소의 표준 방법 (fetch, 타이머 등 지원)
const res = await fetch(url, { signal: AbortSignal.timeout(3000) }); // 3초 후 자동 취소
```
