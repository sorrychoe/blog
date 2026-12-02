// 05장 개념 예제. 실행: node 05-ts-basics/examples.ts
// 에디터에서 변수 위에 마우스를 올려 추론된 타입을 확인하면서 읽어보세요.

console.log('── 1. 타입은 런타임에 사라진다 ──');
function add(a: number, b: number): number {
  return a + b;
}
// JSON.parse 의 반환 타입은 any. 타입 검사를 통과하지만 실제로는 문자열이 들어간다
const fromOutside = JSON.parse('{"a": "1", "b": "2"}');
console.log('add("1", "2") =', add(fromOutside.a, fromOutside.b), '← 숫자 덧셈이 아니라 문자열 연결!');

console.log('\n── 2. 구조적 타이핑 ──');
type Point = { x: number; y: number };
const print = (p: Point) => `(${p.x}, ${p.y})`;
const p3d = { x: 1, y: 2, z: 3 };
console.log(print(p3d), '← z 가 더 있어도 x, y 만 있으면 Point 로 인정');

console.log('\n── 3. 유니온과 내로잉 ──');
function format(id: string | number): string {
  if (typeof id === 'string') return id.toUpperCase();
  return id.toFixed(2);
}
console.log(format('abc'), format(3.14159));

function lengthOf(value: string | string[] | null): number {
  if (value === null) return 0;
  if (Array.isArray(value)) return value.length; // string[]
  return value.length; // string
}
console.log(lengthOf(null), lengthOf(['a', 'b']), lengthOf('hello'));

console.log('\n── 4. 판별 유니온 + never ──');
type ApiResponse =
  | { status: 'loading' }
  | { status: 'success'; data: string[] }
  | { status: 'error'; message: string };

function render(res: ApiResponse): string {
  switch (res.status) {
    case 'loading':
      return '로딩 중...';
    case 'success':
      return `데이터: ${res.data.join(', ')}`;
    case 'error':
      return `에러: ${res.message}`;
    default: {
      const exhaustive: never = res;
      return exhaustive;
    }
  }
}
const responses: ApiResponse[] = [
  { status: 'loading' },
  { status: 'success', data: ['a', 'b'] },
  { status: 'error', message: '서버 오류' },
];
responses.forEach((r) => console.log(render(r)));

console.log('\n── 5. unknown 은 검증해야 쓸 수 있다 ──');
function getName(input: unknown): string {
  // input.name  ← 컴파일 에러
  if (typeof input === 'object' && input !== null && 'name' in input && typeof input.name === 'string') {
    return input.name;
  }
  return '(이름 없음)';
}
console.log(getName({ name: 'kim' }), getName(42), getName({ name: 123 }));

console.log('\n── 6. as const 로 값과 타입을 한 곳에서 ──');
const ROLES = ['admin', 'user', 'guest'] as const;
type Role = (typeof ROLES)[number]; // 'admin' | 'user' | 'guest'
const isRole = (value: string): value is Role => (ROLES as readonly string[]).includes(value);
console.log('admin 은 Role?', isRole('admin'), '/ root 는 Role?', isRole('root'));

console.log('\n── 7. private vs # ──');
class Secret {
  private soft = 'private 키워드';
  #hard = '# 필드';
  reveal() {
    return [this.soft, this.#hard];
  }
}
const secret = new Secret();
// secret.soft ← 컴파일 에러지만...
console.log('런타임 Object.keys:', Object.keys(secret), '← private 은 그냥 일반 속성');
console.log(secret.reveal());

console.log('\n── 8. 리터럴 타입 추론: let vs const ──');
let mutable = 'hello'; // string
const fixed = 'hello'; // 'hello'
mutable = 'world';
console.log(mutable, fixed);
