// 06장 개념 예제. 실행: node 06-ts-advanced/examples.ts
// 이 장의 많은 내용은 "타입" 이라 실행 결과보다 에디터에서 마우스를 올려 보는 것이 중요합니다.

console.log('── 1. 제네릭 함수와 제약 ──');
function first<T>(arr: T[]): T | undefined {
  return arr[0];
}
function longest<T extends { length: number }>(a: T, b: T): T {
  return a.length >= b.length ? a : b;
}
console.log(first([10, 20]), first(['a']), longest('abc', 'de'), longest([1, 2], [3]));

console.log('\n── 2. keyof + 인덱스 접근 타입 ──');
type User = { id: number; name: string; email: string; password: string };
function getProp<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}
const user: User = { id: 1, name: 'kim', email: 'kim@example.com', password: 'secret' };
const userName = getProp(user, 'name'); // string
const userId = getProp(user, 'id'); // number
console.log(userName, userId);

// pick 함수: 반환 타입이 Pick<T, K> 로 정확히 추론된다
function pick<T, K extends keyof T>(obj: T, keys: K[]): Pick<T, K> {
  const result = {} as Pick<T, K>;
  for (const key of keys) result[key] = obj[key];
  return result;
}
const publicUser = pick(user, ['id', 'name']); // { id: number; name: string }
console.log(publicUser);

console.log('\n── 3. 유틸리티 타입으로 파생 타입 만들기 ──');
type PublicUser = Omit<User, 'password'>;
type UpdateUserInput = Partial<Pick<User, 'name' | 'email'>>;
const toPublic = ({ password, ...rest }: User): PublicUser => rest;
const patch: UpdateUserInput = { email: 'new@example.com' };
console.log(toPublic(user), { ...user, ...patch }.email);

console.log('\n── 4. typeof 로 값에서 타입 뽑기 ──');
const defaultConfig = { host: 'localhost', port: 5432, ssl: false };
type Config = typeof defaultConfig;
const loadConfig = (overrides: Partial<Config>): Config => ({ ...defaultConfig, ...overrides });
console.log(loadConfig({ port: 6543 }));

console.log('\n── 5. 매핑 타입 + 템플릿 리터럴 ──');
type Setters<T> = { [K in keyof T & string as `set${Capitalize<K>}`]: (value: T[K]) => void };
function createSetters<T extends Record<string, unknown>>(target: T): Setters<T> {
  const setters: Record<string, (value: unknown) => void> = {};
  for (const key of Object.keys(target)) {
    setters[`set${key[0]!.toUpperCase()}${key.slice(1)}`] = (value) => {
      (target as Record<string, unknown>)[key] = value;
    };
  }
  return setters as Setters<T>;
}
const state = { count: 0, label: 'clicks' };
const { setCount, setLabel } = createSetters(state); // setCount: (value: number) => void
setCount(5);
setLabel('taps');
console.log(state);

console.log('\n── 6. 조건부 타입 + infer (타입만 존재 — 실행 결과 없음) ──');
type UnwrapPromise<T> = T extends Promise<infer V> ? V : T;
async function fetchUser() {
  return user;
}
type Fetched = UnwrapPromise<ReturnType<typeof fetchUser>>; // User
const fetched: Fetched = await fetchUser();
console.log('Fetched 타입의 값:', fetched.name);

console.log('\n── 7. 타입 가드 ──');
function isUser(value: unknown): value is User {
  return (
    typeof value === 'object' &&
    value !== null &&
    'id' in value &&
    typeof value.id === 'number' &&
    'name' in value &&
    typeof value.name === 'string'
  );
}
const inputs: unknown[] = [user, { id: '1', name: 'x' }, null];
console.log(inputs.map(isUser));
const mixed = [1, null, 2, undefined, 3];
const nums = mixed.filter((v): v is number => v != null); // number[]
console.log(nums.map((n) => n * 10));

console.log('\n── 8. satisfies ──');
type Routes = Record<string, { method: 'GET' | 'POST'; auth: boolean }>;
const routes = {
  '/users': { method: 'GET', auth: true },
  '/login': { method: 'POST', auth: false },
} satisfies Routes;
console.log(Object.keys(routes), routes['/login'].method);
