# 06. TypeScript 심화: 제네릭과 타입 조작

> 05장이 "타입을 붙이는 법" 이었다면, 이 장은 **타입으로 타입을 만드는 법**이다.
> 처음엔 어렵게 느껴질 수 있지만, 라이브러리 타입 정의를 읽거나 재사용 가능한 코드를 만들 때 반드시 필요하다.

예제 실행: `node 06-ts-advanced/examples.ts`

---

## 1. 제네릭 (Generics)

Java 의 제네릭과 개념은 같다. **타입을 매개변수로 받는** 함수/클래스/타입이다.

```ts
function first<T>(arr: T[]): T | undefined {
  return arr[0];
}
first([1, 2, 3]);       // T = number 로 추론 → number | undefined
first(['a', 'b']);      // T = string
first<boolean>([]);     // 명시도 가능 (보통은 추론에 맡김)
```

### 제약 조건 (`extends`)

```ts
// T 는 최소한 length 속성을 가져야 한다
function longest<T extends { length: number }>(a: T, b: T): T {
  return a.length >= b.length ? a : b;
}
longest('abc', 'de');       // ✅ string 에는 length 가 있음
longest([1, 2], [3]);       // ✅ 배열도
longest(10, 20);            // ❌ number 에는 length 가 없음
```

### 제네릭 타입과 클래스

```ts
type ApiResponse<T> = { ok: true; data: T } | { ok: false; error: string };
type Page<T> = { items: T[]; total: number; next?: string };

class Cache<K, V> {
  #store = new Map<K, V>();
  get(key: K): V | undefined { return this.#store.get(key); }
  set(key: K, value: V): void { this.#store.set(key, value); }
}

type Box<T = string> = { value: T };   // 기본 타입 매개변수
```

> Java 와 다르게 TS 제네릭은 런타임에 지워지므로(Java 의 type erasure 와 비슷), `new T()` 나 `x instanceof T` 같은 코드는 쓸 수 없다.

---

## 2. `keyof`, `typeof`, 인덱스 접근 타입

### `keyof` — 객체 타입의 키들을 유니온으로

```ts
type User = { id: number; name: string; email: string };
type UserKey = keyof User;   // 'id' | 'name' | 'email'

// 실전: 타입 안전한 속성 접근 함수
function getProp<T, K extends keyof T>(obj: T, key: K): T[K] {
  return obj[key];
}
const user: User = { id: 1, name: 'kim', email: 'k@x.com' };
getProp(user, 'name');     // string 으로 추론
getProp(user, 'age');      // ❌ 'age' 는 User 의 키가 아님
```

### `typeof` (타입 위치) — 값에서 타입 뽑아내기

JS 의 `typeof` 연산자와 이름은 같지만, **타입 위치**에 쓰면 변수의 타입을 가져온다.

```ts
const config = { host: 'localhost', port: 5432, ssl: false };
type Config = typeof config;   // { host: string; port: number; ssl: boolean }

function createServer() { return { listen() {}, close() {} }; }
type Server = ReturnType<typeof createServer>;
```

### 인덱스 접근 타입 `T[K]`

```ts
type UserName = User['name'];            // string
type IdOrName = User['id' | 'name'];     // number | string
type Item = string[][number];            // string — 배열의 원소 타입

const ROLES = ['admin', 'user'] as const;
type Role = (typeof ROLES)[number];      // 'admin' | 'user'
```

---

## 3. 내장 유틸리티 타입 ⭐

매일 쓰는 것들이다. 외워두면 좋다.

| 유틸리티 | 결과 | 실무 예 |
|---|---|---|
| `Partial<T>` | 모든 속성 선택적 | PATCH 요청 본문 |
| `Required<T>` | 모든 속성 필수 | 기본값 병합 후의 설정 |
| `Readonly<T>` | 모든 속성 readonly | 불변 상태 |
| `Pick<T, K>` | K 속성만 | API 응답에서 일부 필드만 |
| `Omit<T, K>` | K 속성 제외 | `Omit<User, 'password'>` |
| `Record<K, V>` | 키가 K, 값이 V 인 객체 | `Record<Role, string[]>` |
| `Exclude<U, X>` | 유니온에서 X 제거 | `Exclude<Status, 'deleted'>` |
| `Extract<U, X>` | 유니온에서 X 만 | |
| `NonNullable<T>` | null, undefined 제거 | |
| `ReturnType<F>` | 함수 반환 타입 | |
| `Parameters<F>` | 함수 매개변수 튜플 | |
| `Awaited<T>` | Promise 를 벗긴 타입 | `Awaited<ReturnType<typeof fetchUser>>` |

```ts
type User = { id: number; name: string; password: string; createdAt: Date };

type PublicUser = Omit<User, 'password'>;                 // 응답용
type CreateUserInput = Pick<User, 'name' | 'password'>;   // 생성 요청
type UpdateUserInput = Partial<CreateUserInput>;          // 수정 요청
```

**핵심 아이디어: 원본 타입(`User`) 하나를 정의하고 나머지는 파생시킨다.** `User` 에 필드가 추가되면 파생 타입들도 자동으로 따라온다.

---

## 4. 매핑 타입 (Mapped Types)

**기존 타입의 키를 순회하며 새 타입을 만드는** 문법이다. 위 유틸리티 타입들은 전부 이것으로 만들어져 있다.

```ts
// [K in keyof T] : T 의 각 키 K 에 대해
type MyPartial<T> = { [K in keyof T]?: T[K] };
type Nullable<T> = { [K in keyof T]: T[K] | null };
type Flags<T> = { [K in keyof T]: boolean };

// 수정자 제거: -? (선택 → 필수), -readonly
type Mutable<T> = { -readonly [K in keyof T]: T[K] };
```

### 키 재매핑 (`as`)

```ts
// 키 이름 바꾸기 — 템플릿 리터럴 타입과 함께
type Setters<T> = {
  [K in keyof T & string as `set${Capitalize<K>}`]: (value: T[K]) => void;
};
type UserSetters = Setters<{ name: string; age: number }>;
// { setName: (value: string) => void; setAge: (value: number) => void }

// 키 걸러내기 — never 로 매핑하면 그 키는 사라진다
type OnlyStrings<T> = {
  [K in keyof T as T[K] extends string ? K : never]: T[K];
};
```

---

## 5. 조건부 타입과 `infer`

**타입 수준의 삼항 연산자**이다.

```ts
type IsString<T> = T extends string ? true : false;
type A = IsString<'hi'>;   // true
type B = IsString<42>;     // false
```

### `infer` — 타입에서 일부를 "추출"

패턴 매칭처럼, `extends` 오른쪽의 특정 위치에 있는 타입을 변수로 잡아낸다.

```ts
type ElementType<T> = T extends (infer E)[] ? E : never;
type X = ElementType<string[]>;          // string

type UnwrapPromise<T> = T extends Promise<infer V> ? V : T;
type Y = UnwrapPromise<Promise<number>>; // number

type FirstArg<F> = F extends (first: infer A, ...rest: any[]) => any ? A : never;
type Z = FirstArg<(id: number, name: string) => void>;  // number
```

### 분배 법칙

조건부 타입에 유니온을 넣으면 **각 멤버에 따로 적용**된다.

```ts
type ToArray<T> = T extends any ? T[] : never;
type R = ToArray<string | number>;   // string[] | number[]  (not (string | number)[])

// 내장 Exclude 의 정체
type MyExclude<T, U> = T extends U ? never : T;
type S = MyExclude<'a' | 'b' | 'c', 'a'>;   // 'b' | 'c'
```

---

## 6. 템플릿 리터럴 타입

문자열 리터럴 타입을 조합한다.

```ts
type HttpMethod = 'GET' | 'POST';
type Path = '/users' | '/posts';
type Route = `${HttpMethod} ${Path}`;
// 'GET /users' | 'GET /posts' | 'POST /users' | 'POST /posts'

type EventName<T extends string> = `on${Capitalize<T>}`;
type Click = EventName<'click'>;   // 'onClick'
```

내장 문자열 유틸리티: `Uppercase`, `Lowercase`, `Capitalize`, `Uncapitalize`

---

## 7. 사용자 정의 타입 가드와 `satisfies`

### 타입 가드 (`value is T`)

반환 타입이 `value is T` 인 함수가 `true` 를 반환하면, 호출한 쪽에서 `value` 가 `T` 로 좁혀진다. **런타임 검증과 타입 내로잉을 연결**하는 다리이다.

```ts
type User = { id: number; name: string };

function isUser(value: unknown): value is User {
  return (
    typeof value === 'object' && value !== null &&
    'id' in value && typeof value.id === 'number' &&
    'name' in value && typeof value.name === 'string'
  );
}

const data: unknown = JSON.parse(body);
if (isUser(data)) {
  data.name;      // ✅ User 로 좁혀짐
}

// 배열 filter 와 함께
const values = [1, null, 2, undefined];
const nums = values.filter((v): v is number => v != null);   // number[]
```

> ⚠️ 타입 가드의 구현이 틀려도 TS 는 믿는다. `return true` 만 해도 컴파일된다. 가드 함수는 꼼꼼하게 테스트하자.

### `satisfies` — 검사는 하되 추론은 유지

```ts
type Routes = Record<string, { method: 'GET' | 'POST'; auth: boolean }>;

const routes = {
  '/users': { method: 'GET', auth: true },
  '/login': { method: 'POST', auth: false },
} satisfies Routes;          // Routes 모양인지 검사 ✅

routes['/users'];            // ✅ 키가 정확히 추론됨
routes['/nope'];             // ❌ 에러 — `: Routes` 로 선언했다면 아무 키나 허용됐을 것
```
