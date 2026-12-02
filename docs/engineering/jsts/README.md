# JavaScript & TypeScript 실전 학습

**다른 프로그래밍 언어를 이미 다룰 줄 알고, 백엔드 기초 지식이 있는 개발자**를 위한 JavaScript / TypeScript 학습 레포지토리이다.

변수나 반복문 같은 기초는 건너뛰고, **JS/TS 만의 특징**(클로저, `this`, 이벤트 루프, 구조적 타이핑, 판별 유니온 등)과 **백엔드 개발에 바로 쓰이는 내용**에 집중한다. 각 장은 개념 설명과 직접 실행해 볼 수 있는 예제로 구성되어 있다.

---

## 커리큘럼

| 장 | 주제 | 예제 | 언어 |
|---|---|---|---|
| [01](01-js-basics/) | 변수, 타입 함정, 함수, **클로저**, **`this`** | `examples.js` |  JS |
| [02](02-objects-arrays/) | 구조 분해, 스프레드, **배열 메서드**, 불변성, 클래스 | `examples.js` |  JS |
| [03](03-async/) | **이벤트 루프**, Promise, async/await, 병렬 처리 | `examples.js` |  JS |
| [04](04-node-modules/) | ES 모듈, npm, 내장 모듈, 스트림, **`node:http`** | `examples/main.js`, `examples/server.js` |  JS |
| [05](05-ts-basics/) | 타입 추론, 구조적 타이핑, **내로잉**, **판별 유니온** | `examples.ts` |  TS |
| [06](06-ts-advanced/) | **제네릭**, `keyof`, 유틸리티 타입, 매핑/조건부 타입 | `examples.ts` |  TS |

장마다 이전 장의 내용을 사용하므로 **순서대로 진행하는 것을 권장**한다. JS 에 익숙하다면 01~02 장은 빠르게 훑어도 된다.

---

## 시작하기

### 요구 사항

- **Node.js 24.2 이상** (권장: 최신 LTS 또는 Current)
  - `.ts` 파일을 빌드 없이 바로 실행(type stripping)하고, `import.meta.main` 을 사용하기 때문이다.
  - `node -v` 로 확인하자.
- 에디터: TypeScript 지원이 좋은 **VS Code** 를 권장한다. (타입 위에 마우스를 올려 추론 결과를 보는 것이 학습에 큰 도움이 된다)

### 설치

```bash
git clone <이 레포 주소>
cd jsts-practice
npm install          # TypeScript 컴파일러(타입 검사용)와 Node 타입 정의 설치
```

### 주요 명령어

```bash
node 01-js-basics/examples.js      # JS 예제 실행
node 05-ts-basics/examples.ts      # .ts 도 node 로 바로 실행
npm run typecheck                  # 전체 TypeScript 타입 검사
```

> ⚠️ `node` 로 `.ts` 를 실행하면 **타입만 지우고 실행할 뿐, 타입 검사는 하지 않는다.** 타입을 확인하려면 `npm run typecheck` 를 실행하자.

---

## 학습 방법

1. 각 장의 **README.md** 로 개념을 익힌다. 다른 언어(Java, Python 등)와 비교하는 설명이 많다.
2. **examples** 파일을 실행해 출력과 주석을 비교한다.
3. 값을 바꾸거나 코드를 고쳐 보며 동작을 확인한다.

---

## 레포지토리 구조

```
jsts-practice/
├── README.md              # 이 문서
├── package.json           # "type": "module" (ES 모듈), npm scripts
├── tsconfig.json          # TS 설정 (strict, type stripping 호환)
├── 01-js-basics/
│   ├── README.md          # 개념 설명
│   └── examples.js        # 실행해 보는 예제
├── 02-objects-arrays/
├── 03-async/
├── 04-node-modules/
├── 05-ts-basics/
└── 06-ts-advanced/
```

### 사용한 도구에 대해

외부 라이브러리 없이 **Node.js 내장 기능만** 사용한다. 언어 자체와 런타임을 이해하는 데 집중하기 위해서이다.

| 용도 | 사용한 것 | 실무에서 흔히 쓰는 대안 |
|---|---|---|
| HTTP 서버 | `node:http` | Express, Fastify, NestJS |
| TS 실행 | Node 내장 type stripping | tsx, ts-node, tsc 빌드 |

### 이 레포의 TypeScript 설정에 대해

Node 가 `.ts` 를 직접 실행할 수 있도록 **타입을 지우기만 하면 되는 문법(erasable syntax)** 만 허용한다. 따라서 `enum`, `namespace`, 생성자 매개변수 프로퍼티(`constructor(private x)`)는 사용할 수 없고, 상대 경로 import 에는 `.ts` 확장자를 붙인다. 자세한 내용은 [05장](05-ts-basics/README.md#1-typescript-의-정체-실행-전에-지워지는-타입)을 참고하자.
