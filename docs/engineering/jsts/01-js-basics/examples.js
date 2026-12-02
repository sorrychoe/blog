// 01장 개념 예제. 실행: node 01-js-basics/examples.js
// 각 섹션의 출력과 주석을 비교하며 읽어보세요.

console.log('── 1. const 는 재할당만 막는다 ──');
const user = { name: 'kim' };
user.name = 'lee';
console.log(user); // { name: 'lee' }

console.log('\n── 2. var vs let 스코프 ──');
if (true) {
  var leaked = 'var 는 블록 밖으로 샌다';
  let contained = 'let 은 블록 안에만';
}
console.log(leaked);
console.log(typeof contained); // 'undefined' (선언되지 않은 이름에 typeof 는 에러가 안 남)

console.log('\n── 3. 타입 함정 ──');
console.log('0.1 + 0.2 =', 0.1 + 0.2);
console.log('typeof null =', typeof null);
console.log('Array.isArray([]) =', Array.isArray([]));
console.log('2 ** 53 + 1 =', 2 ** 53 + 1, '(정밀도 손실)');
console.log('2n ** 53n + 1n =', 2n ** 53n + 1n);

console.log('\n── 4. == vs === ──');
console.log("0 == ''  :", 0 == '');
console.log("0 === '' :", 0 === '');

console.log('\n── 5. || vs ?? ──');
const config = { port: 0, host: '' };
console.log('port || 3000 =', config.port || 3000, '← 0 이 무시됨');
console.log('port ?? 3000 =', config.port ?? 3000);
console.log('db?.host =', config.db?.host);

console.log('\n── 6. 함수와 매개변수 ──');
const greet = (name = '손님', ...rest) => `${name} ${JSON.stringify(rest)}`;
console.log(greet());
console.log(greet('kim', 1, 2));
const add = (a, b) => a + b;
console.log('add(1) =', add(1), '← 인자 개수를 검사하지 않는다');

console.log('\n── 7. 클로저 ──');
function createCounter() {
  let count = 0;
  return { increment: () => ++count, get: () => count };
}
const c1 = createCounter();
const c2 = createCounter();
c1.increment();
c1.increment();
console.log('c1:', c1.get(), 'c2:', c2.get(), 'c1.count:', c1.count);

function makeAdder(x) {
  return (y) => x + y;
}
const add10 = makeAdder(10);
console.log('add10(5) =', add10(5));

console.log('\n── 8. 루프와 클로저 ──');
const varFns = [];
const letFns = [];
for (var i = 0; i < 3; i++) varFns.push(() => i);
for (let j = 0; j < 3; j++) letFns.push(() => j);
console.log('var:', varFns.map((f) => f())); // [3, 3, 3]
console.log('let:', letFns.map((f) => f())); // [0, 1, 2]

console.log('\n── 9. this ──');
const obj = {
  name: 'obj',
  hello() {
    return this?.name;
  },
  arrowHello: () => typeof this, // 화살표 함수: 모듈 최상위의 this (undefined)
};
console.log('obj.hello() =', obj.hello());
const detached = obj.hello;
console.log('detached() =', detached(), '← this 를 잃어버림');
console.log('bind 후 =', obj.hello.bind(obj)());
console.log('call 로 다른 this =', obj.hello.call({ name: 'other' }));
console.log('arrowHello() =', obj.arrowHello());
