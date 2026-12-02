// 02장 개념 예제. 실행: node 02-objects-arrays/examples.js

console.log('── 1. 구조 분해 ──');
const user = { name: 'kim', age: 30, password: 'secret', address: { city: '서울' } };
const {
  name,
  role = 'guest',
  address: { city },
} = user;
console.log(name, role, city);

const { password, ...safeUser } = user;
console.log('password 제외:', safeUser);

function createUser({ name, role = 'user', active = true }) {
  return { name, role, active };
}
console.log(createUser({ name: 'lee' }));

console.log('\n── 2. 스프레드는 얕은 복사 ──');
const original = { name: 'kim', tags: ['a'] };
const shallow = { ...original };
const deep = structuredClone(original);
shallow.tags.push('b');
console.log('original.tags:', original.tags, '← 같이 바뀜');
console.log('deep.tags    :', deep.tags);

console.log('\n── 3. 배열 메서드 ──');
const users = [
  { name: 'kim', age: 30, active: true },
  { name: 'lee', age: 25, active: false },
  { name: 'park', age: 35, active: true },
];
console.log('map    :', users.map((u) => u.name));
console.log('filter :', users.filter((u) => u.active).map((u) => u.name));
console.log('find   :', users.find((u) => u.age > 28)?.name);
console.log('some   :', users.some((u) => u.age > 30));
console.log('reduce :', users.reduce((sum, u) => sum + u.age, 0));
console.log(
  '체이닝 :',
  users
    .filter((u) => u.active)
    .toSorted((a, b) => b.age - a.age)
    .map((u) => u.name),
);
console.log('원본 순서 유지:', users.map((u) => u.name));
console.log('sort 함정:', [10, 9, 1].sort(), 'vs', [10, 9, 1].sort((a, b) => a - b));

console.log('\n── 4. 그룹핑 ──');
const grouped = users.reduce((groups, u) => {
  const key = u.active ? 'active' : 'inactive';
  (groups[key] ??= []).push(u.name);
  return groups;
}, {});
console.log('reduce      :', grouped);
console.log('Object.groupBy:', Object.groupBy(users, (u) => (u.active ? 'active' : 'inactive')));

console.log('\n── 5. Object.entries / fromEntries ──');
const prices = { apple: 1000, banana: 500 };
console.log(Object.fromEntries(Object.entries(prices).map(([k, v]) => [k, v * 2])));

console.log('\n── 6. Map / Set ──');
const map = new Map();
map.set(1, 'number one').set('1', 'string one');
console.log(map.get(1), '/', map.get('1'), '/ size', map.size);
const obj = {};
obj[1] = 'number one';
obj['1'] = 'string one';
console.log('객체는 키를 문자열로 바꾼다:', obj);
console.log('중복 제거:', [...new Set([1, 2, 2, 3, 3])]);

console.log('\n── 7. 클래스 ──');
class Account {
  #balance = 0;
  owner;
  constructor(owner) {
    this.owner = owner;
  }
  deposit(amount) {
    this.#balance += amount;
    return this;
  }
  get balance() {
    return this.#balance;
  }
}
class SavingsAccount extends Account {
  constructor(owner, rate) {
    super(owner);
    this.rate = rate;
  }
  addInterest() {
    return this.deposit(this.balance * this.rate);
  }
}
const acc = new SavingsAccount('kim', 0.1).deposit(1000).addInterest();
console.log('balance:', acc.balance);
console.log('Object.keys:', Object.keys(acc), '← #balance 는 보이지 않음');
console.log('instanceof Account:', acc instanceof Account);

console.log('\n── 8. JSON ──');
console.log(JSON.stringify({ at: new Date(0), fn() {}, u: undefined, m: new Map([[1, 2]]) }));
try {
  JSON.parse('{ bad json }');
} catch (err) {
  console.log(err.name, '-', err.message);
}
