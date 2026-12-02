# 05. TypeScript 기초: 타입 시스템의 핵심

> TypeScript(TS) 는 **JavaScript 에 정적 타입을 얹은 언어**이다. Java 나 C# 의 타입 시스템을 떠올리면 비슷한 부분도 많지만, 근본적으로 다른 점이 몇 가지 있다. 이 장은 그 차이에 집중한다.

예제 실행: `node 05-ts-basics/examples.ts`

---

## 1. TypeScript 의 정체: "실행 전에 지워지는 타입"

가장 중요한 사실 하나: **TS 의 타입은 런타임에 존재하지 않는다.**

```ts
function add(a: number, b: number): number {
  return a + b;
}
```

위 코드는 실행될 때 타입이 지워져 그냥 JS 가 된다.

```js
function add(a, b) {
  return a + b;
}
```

그래서 다음과 같은 결과가 나온다.

- 타입은 **개발 중 실수를 잡아주는 도구**일 뿐, 실행 중에 검사해 주지 않는다.
- 외부에서 들어오는 데이터(HTTP 요청 본문, DB 결과, `JSON.parse`)는 타입이 붙어 있어도 **실제로 그 모양인지 런타임에 직접 검증**해야 한다. (06장의 타입 가드 참고)
- Java 처럼 런타임에 타입 정보를 보고 분기(`instanceof MyInterface`)할 수 없다. `interface` 는 실행 시점에 존재하지 않기 때문이다.

### 예제에서 TS 를 실행하는 방법

Node 22.18+ / 23.6+ 는 `.ts` 파일의 **타입만 지우고 바로 실행**할 수 있다 (type stripping). 별도 빌드가 필요 없다.

```bash
node 05-ts-basics/examples.ts   # 실행 (타입 검사는 하지 않음!)
npm run typecheck                # tsc 로 타입 검사만 (파일 생성 없음)
```

⚠️ **`node` 로 실행하는 것은 타입 검사를 하지 않는다.** 타입이 틀려도 실행은 된다. 반드시 `npm run typecheck` 로 확인하자. (VS Code 같은 에디터는 작성 중에 실시간으로 빨간 줄을 보여준다)

타입을 지우기만 하는 방식이라 **런타임 코드를 생성하는 TS 문법은 쓸 수 없다.** `tsconfig.json` 의 `erasableSyntaxOnly: true` 가 이것을 검사한다.

| 쓸 수 없는 문법 | 대안 |
|---|---|
| `enum Status { A, B }` | 문자열 리터럴 유니온 `type Status = 'A' \| 'B'` |
| `namespace Foo {}` | ES 모듈 |
| `constructor(private x: number)` (매개변수 프로퍼티) | 필드 선언 후 생성자에서 대입 |

실무에서도 위 대안들이 점점 더 선호되는 추세라, 잃는 것은 거의 없다.

---

## 2. 타입 표기와 추론

```ts
// 변수: 대부분 추론에 맡긴다
let count = 0;              // number 로 추론
const name = 'kim';         // 'kim' (리터럴 타입! const 는 바뀌지 않으니까)
let id: string | number;    // 초기값이 없거나 넓은 타입이 필요할 때만 명시

// 기본 타입
const ok: boolean = true;
const big: bigint = 10n;
const nums: number[] = [1, 2, 3];              // 또는 Array<number>
const pair: [string, number] = ['age', 30];    // 튜플: 길이와 위치별 타입 고정
const nothing: null = null;

// 객체
const user: { name: string; age?: number; readonly id: number } = { name: 'kim', id: 1 };
//                          └ 선택 속성     └ 읽기 전용

// 함수: 매개변수는 명시, 반환 타입은 추론되지만 공개 API 에는 명시하는 것을 권장
function greet(name: string, greeting = '안녕'): string {
  return `${greeting}, ${name}`;
}
const double = (n: number): number => n * 2;
function log(message: string): void {}          // 반환값 없음
```

> **언제 타입을 쓸까?** 함수 매개변수와 export 하는 함수의 반환 타입에는 쓰고, 지역 변수는 추론에 맡기는 것이 일반적이다.

---

## 3. `type` 과 `interface`

둘 다 객체의 모양에 이름을 붙인다.

```ts
type User = {
  id: number;
  name: string;
};

interface Product {
  id: number;
  price: number;
}
interface DigitalProduct extends Product {    // 확장
  downloadUrl: string;
}
type Admin = User & { permissions: string[] };  // type 은 & (교차 타입) 로 확장
```

| | `type` | `interface` |
|---|---|---|
| 객체 모양 | ✅ | ✅ |
| 유니온, 튜플, 원시 타입 별칭 | ✅ `type Id = string \| number` | ❌ |
| 확장 | `&` | `extends` |
| 같은 이름 재선언 시 병합 | ❌ | ✅ (라이브러리 타입 확장에 사용) |

**어느 쪽을 써도 괜찮다.** 팀 컨벤션을 따르자. 이 시리즈의 예제는 유니온과 함께 쓰기 편한 `type` 을 주로 쓴다.

---

## 4. 구조적 타이핑 (Structural Typing) ⭐

Java 는 **이름**으로 타입 호환성을 판단한다 (`implements` 를 선언해야 그 타입). TS 는 **모양**으로 판단한다. 필요한 속성을 다 가지고 있으면 같은 타입으로 취급한다. (오리처럼 걷고 꽥꽥거리면 오리다 = 덕 타이핑의 정적 버전)

```ts
type Point = { x: number; y: number };

function print(p: Point) {
  console.log(p.x, p.y);
}

const p3d = { x: 1, y: 2, z: 3 };
print(p3d);                          // ✅ OK — x, y 가 있으니까. z 가 더 있어도 괜찮다

print({ x: 1, y: 2, z: 3 });         // ❌ 에러 — 객체 리터럴을 "직접" 넘기면 초과 속성을 검사한다
                                     //    (오타 방지를 위한 특별 규칙)

class Pt { x = 0; y = 0; }
print(new Pt());                     // ✅ 클래스 인스턴스도 모양만 맞으면 OK
```

---

## 5. 유니온, 리터럴 타입, 내로잉 ⭐

### 유니온 타입: "A 또는 B"

```ts
type Id = string | number;
type Status = 'active' | 'inactive' | 'banned';   // 리터럴 유니온 — enum 대신 사용

let s: Status = 'active';
s = 'deleted';   // ❌ 에러: 오타나 잘못된 값을 컴파일 시점에 잡는다
```

### 내로잉 (Narrowing): 타입 좁히기

유니온 타입의 값은 **모든 멤버에 공통인 것만** 쓸 수 있다. 조건문으로 타입을 좁히면 TS 가 그 블록 안에서 더 구체적인 타입으로 인식한다.

```ts
function format(id: string | number) {
  id.toUpperCase();              // ❌ number 에는 없으니까
  if (typeof id === 'string') {
    return id.toUpperCase();     // ✅ 여기서 id 는 string
  }
  return id.toFixed(0);          // ✅ 여기서 id 는 number (string 은 위에서 return 했으니까)
}
```

TS 가 이해하는 내로잉 방법들:

```ts
typeof x === 'string'          // 원시 타입
x instanceof Date              // 클래스
'swim' in animal               // 속성 존재
x === null, x !== undefined    // 동등 비교
if (x) { }                     // truthy (null/undefined 제거)
Array.isArray(x)
```

### 판별 유니온 (Discriminated Union) ⭐⭐

**공통 리터럴 필드(판별자)** 로 구분되는 유니온이다. TS 에서 가장 강력하고 실무에서 많이 쓰는 패턴이다.

```ts
type ApiResponse =
  | { status: 'loading' }
  | { status: 'success'; data: string[] }
  | { status: 'error'; message: string };

function render(res: ApiResponse) {
  switch (res.status) {
    case 'loading':
      return '로딩 중...';
    case 'success':
      return res.data.join(', ');   // ✅ 여기서는 data 가 있다는 걸 안다
    case 'error':
      return res.message;           // ✅ 여기서는 message 가 있다는 걸 안다
  }
}
```

Java 라면 `ApiResponse` 인터페이스와 구현 클래스 3개를 만들었을 것을, 타입 선언 몇 줄로 해결한다. 그리고 **잘못된 상태 조합**(`status: 'success'` 인데 `data` 가 없는 객체)을 아예 만들 수 없게 된다.

### `never` 로 빠뜨린 case 잡기

```ts
function render(res: ApiResponse): string {
  switch (res.status) {
    case 'loading': return '...';
    case 'success': return res.data.join();
    case 'error':   return res.message;
    default: {
      const _exhaustive: never = res;   // 모든 case 를 처리했다면 res 는 never
      throw new Error('unreachable');
    }
  }
}
```

나중에 `{ status: 'empty' }` 를 유니온에 추가하면, `default` 에 도달할 수 있게 되어 `res` 가 `never` 가 아니게 되므로 **컴파일 에러**가 난다. 처리 누락을 컴파일러가 찾아준다.

---

## 6. `any`, `unknown`, `never`

| 타입 | 의미 | 할당 받기 | 사용하기 |
|---|---|---|---|
| `any` | 타입 검사 끄기 🚫 | 뭐든 OK | 뭐든 OK (검사 안 함) |
| `unknown` | "뭔지 모름" ✅ | 뭐든 OK | **내로잉해야만** 사용 가능 |
| `never` | 불가능한 값 | 아무것도 안 됨 | 도달 불가능한 코드 |

```ts
const a: any = JSON.parse(input);
a.foo.bar.baz();              // 컴파일 OK → 런타임에 터짐 💥

const u: unknown = JSON.parse(input);
u.foo;                        // ❌ 컴파일 에러
if (typeof u === 'object' && u !== null && 'foo' in u) {
  u.foo;                      // ✅ 검증 후에만 접근 가능
}
```

**외부 입력은 `unknown` 으로 받고 검증하자.** `any` 는 타입 시스템에 구멍을 뚫는 것과 같다.

---

## 7. 타입 단언 (`as`, `!`) — 조심해서

```ts
const input = document.getElementById('name') as HTMLInputElement;  // "내가 더 잘 알아"
const user = users.find((u) => u.id === 1)!;                        // "null 아님을 보장해"
```

단언은 **컴파일러에게 거짓말을 할 수 있는** 기능이다. 런타임 검사는 전혀 하지 않는다. 틀리면 런타임 에러가 난다. 가능하면 내로잉(`if (!user) throw ...`)을 쓰자.

### `as const`

```ts
const ROLES = ['admin', 'user', 'guest'] as const;   // readonly ['admin', 'user', 'guest']
type Role = (typeof ROLES)[number];                   // 'admin' | 'user' | 'guest'
```

값과 타입을 한 곳에서 관리하는 유용한 패턴이다. (`typeof` 와 인덱스 접근 타입은 06장에서 자세히)

---

## 8. 클래스와 TS

```ts
interface Repository {
  findById(id: number): User | undefined;
}

class MemoryUserRepository implements Repository {   // implements: 모양을 검사받겠다는 선언
  readonly #users = new Map<number, User>();         // # : 런타임에도 진짜 private
  private cacheHits = 0;                             // private: 컴파일 시점에만 검사 (JS 로는 접근 가능)
  protected name = 'memory';                         // 하위 클래스에서 접근 가능

  findById(id: number): User | undefined {
    return this.#users.get(id);
  }
}
```

> `private` 키워드는 타입 검사에서만 막아주고, 실행 시점엔 일반 속성이다. 진짜 숨기려면 JS 의 `#` 를 쓰자.

### `import type`

```ts
import type { User } from './types.ts';       // 타입만 가져온다 → 실행 시 import 문 자체가 사라짐
import { createUser, type Role } from './user.ts';
```

예제의 `tsconfig` 는 `verbatimModuleSyntax` 가 켜져 있어서 타입만 import 할 때는 `type` 을 꼭 붙여야 한다. 그래야 type stripping 이 정확히 동작한다.

---

## 9. tsconfig.json 핵심 옵션 (예제 설정)

```jsonc
{
  "compilerOptions": {
    "strict": true,                    // 엄격 모드 묶음. 항상 켤 것 (null 체크 등)
    "noUncheckedIndexedAccess": true,  // arr[0] 의 타입이 T | undefined 가 됨 (더 안전)
    "module": "nodenext",              // Node 의 ESM 규칙을 따름
    "noEmit": true,                    // tsc 는 검사만, JS 파일 생성 안 함
    "allowImportingTsExtensions": true,// import './a.ts' 허용 (Node 가 직접 실행하므로)
    "erasableSyntaxOnly": true,        // enum 등 지울 수 없는 문법 금지
    "verbatimModuleSyntax": true       // 타입 import 에 type 키워드 강제
  }
}
```
