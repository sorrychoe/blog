// 03장 개념 예제. 실행: node 03-async/examples.js
// 이 파일은 ES 모듈이라 최상위에서 바로 await 를 쓸 수 있다 (top-level await).

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// ms 만큼 걸리는 가짜 API
const fakeFetch = async (name, ms = 300) => {
  await sleep(ms);
  return `${name} 데이터`;
};

console.log('── 1. 실행 순서: 동기 → 마이크로태스크 → 태스크 ──');
const order = [];
order.push('sync 1');
setTimeout(() => order.push('setTimeout'), 0);
Promise.resolve().then(() => order.push('promise.then'));
queueMicrotask(() => order.push('queueMicrotask'));
order.push('sync 2');
await sleep(10);
console.log(order.join(' → '));

console.log('\n── 2. 순차 vs 병렬 ──');
let start = Date.now();
await fakeFetch('user');
await fakeFetch('posts');
await fakeFetch('stats');
console.log(`순차: ${Date.now() - start}ms`);

start = Date.now();
const results = await Promise.all([fakeFetch('user'), fakeFetch('posts'), fakeFetch('stats')]);
console.log(`병렬: ${Date.now() - start}ms`, results);

console.log('\n── 3. forEach 는 await 를 기다리지 않는다 ──');
const done = [];
[1, 2, 3].forEach(async (n) => {
  await sleep(10);
  done.push(n);
});
console.log('forEach 직후:', done, '← 비어 있음');
await sleep(50);
console.log('50ms 후:', done);

console.log('\n── 4. Promise 조합 함수 ──');
const ok = (v, ms) => sleep(ms).then(() => v);
const fail = (msg, ms) => sleep(ms).then(() => Promise.reject(new Error(msg)));

const settled = await Promise.allSettled([ok('a', 10), fail('b 실패', 5)]);
console.log('allSettled:', settled.map((r) => (r.status === 'fulfilled' ? r : { status: r.status, reason: r.reason.message })));
console.log('race      :', await Promise.race([ok('느림', 50), ok('빠름', 10)]));
console.log('any       :', await Promise.any([fail('x', 5), ok('첫 성공', 20)]));
try {
  await Promise.all([ok('a', 50), fail('하나 실패', 10)]);
} catch (err) {
  console.log('all       : 즉시 reject →', err.message);
}

console.log('\n── 5. return vs return await ──');
async function withoutAwait() {
  try {
    return fail('잡히지 않음', 1);
  } catch {
    return 'catch 됨';
  }
}
async function withAwait() {
  try {
    return await fail('잡힘', 1);
  } catch {
    return 'catch 됨';
  }
}
console.log('return await :', await withAwait());
console.log('return       :', await withoutAwait().catch((e) => `밖으로 샘: ${e.message}`));

console.log('\n── 6. 에러 cause 연결 ──');
try {
  try {
    JSON.parse('{oops');
  } catch (err) {
    throw new Error('설정 파일을 읽을 수 없습니다', { cause: err });
  }
} catch (err) {
  console.log(err.message, '← 원인:', err.cause.name);
}

console.log('\n── 7. AbortSignal.timeout ──');
const { setTimeout: sleepWithSignal } = await import('node:timers/promises');
try {
  await sleepWithSignal(1000, null, { signal: AbortSignal.timeout(50) });
} catch (err) {
  console.log('50ms 후 취소됨:', err.name);
}
