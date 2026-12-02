# 04. Node.js: 모듈, npm, 내장 모듈, HTTP 서버

> 브라우저 밖에서 JavaScript 를 실행하는 런타임이 **Node.js** 이다.
> 이 장에서는 코드를 파일로 나누는 방법(모듈), 패키지 관리(npm), 그리고 프레임워크 없이 `node:http` 만으로 REST API 를 만드는 방법을 배운다.
> Express 같은 프레임워크가 내부에서 무엇을 해주는지 이해하게 된다.

예제 실행: `node 04-node-modules/examples/main.js` (HTTP 서버 예제는 `node 04-node-modules/examples/server.js`)

---

## 1. 모듈 시스템: ES Modules vs CommonJS

JS 에는 역사적인 이유로 모듈 시스템이 두 개 있다.

| | **ES Modules (ESM)** ✅ | CommonJS (CJS) |
|---|---|---|
| 문법 | `import` / `export` | `require()` / `module.exports` |
| 표준 | JS 언어 표준 (브라우저도 지원) | Node 전용 (옛날 방식) |
| 로딩 | 정적 분석 가능, top-level `await` 지원 | 동적, 동기 |
| 활성화 | `package.json` 에 `"type": "module"` 또는 `.mjs` | 기본값 또는 `.cjs` |

**새 프로젝트는 ESM 을 쓰자.** 이 시리즈의 예제도 `package.json` 에 `"type": "module"` 이 설정되어 있다. CommonJS 는 오래된 코드나 라이브러리를 읽을 수 있을 정도면 된다.

### export / import

```js
// math.js
export const PI = 3.14;                 // named export (여러 개 가능)
export function add(a, b) { return a + b; }
export default class Calculator {}      // default export (모듈당 하나)

// main.js
import Calculator, { add, PI as CIRCLE_PI } from './math.js';  // ⚠️ 확장자 .js 필수
import * as math from './math.js';      // 전부를 객체 하나로
const { heavy } = await import('./heavy.js');  // 동적 import (필요할 때 로딩)
```

> **named vs default**: 실무에서는 named export 를 선호하는 경우가 많다. 이름이 고정되어 검색과 자동 import, 리팩터링이 쉽기 때문이다.

### CommonJS 를 만나면

```js
const fs = require('fs');
const { add } = require('./math');
module.exports = { add };      // 또는 exports.add = add;
```

### 모듈의 특징

- **모듈 스코프**: 파일마다 독립적인 스코프. `export` 하지 않은 변수는 밖에서 보이지 않는다.
- **싱글턴**: 같은 모듈을 여러 곳에서 import 해도 **한 번만 실행**되고 같은 인스턴스를 공유한다. (DB 커넥션 풀 같은 것을 모듈에서 만들어 export 하는 패턴이 이래서 동작한다)
- **strict mode** 가 자동으로 켜진다.
- `__dirname`, `__filename` 이 없다 → `import.meta.dirname`, `import.meta.filename` (Node 20.11+)

---

## 2. npm 과 package.json

**npm** 은 Node 의 패키지 매니저이다. Java 의 Maven/Gradle, Python 의 pip 에 해당한다.

```bash
npm init -y                  # package.json 생성
npm install express          # 의존성 추가 → dependencies
npm install -D typescript    # 개발용 의존성 → devDependencies (빌드/테스트 도구)
npm install                  # package.json 기준으로 전부 설치 (clone 직후)
npm ci                       # package-lock.json 그대로 설치 (CI 서버용, 더 엄격)
npm run test                 # scripts 실행
npx tsc                      # node_modules/.bin 의 도구 실행
```

```jsonc
{
  "name": "my-api",
  "type": "module",               // ESM 사용
  "scripts": {                    // npm run <이름> 으로 실행할 명령
    "dev": "node --watch src/app.js",
    "test": "node --test"
  },
  "dependencies": {
    "express": "^5.1.0"           // ^ : 5.x.x 범위의 최신 (메이저 버전 고정)
  },                              // ~ : 5.1.x 범위의 최신 (마이너 버전 고정)
  "devDependencies": {
    "typescript": "^5.9.0"
  }
}
```

- **`node_modules/`**: 설치된 패키지. 용량이 크고 언제든 다시 만들 수 있으므로 **git 에 올리지 않는다** (`.gitignore`).
- **`package-lock.json`**: 실제로 설치된 정확한 버전 기록. **git 에 반드시 올린다.** 팀원과 서버가 똑같은 버전을 쓰게 해준다.

### 유용한 Node 실행 옵션

```bash
node --watch app.js          # 파일 변경 시 자동 재시작 (nodemon 불필요)
node --env-file=.env app.js  # .env 파일을 환경 변수로 로딩 (dotenv 불필요)
node --test                  # 내장 테스트 러너 (*.test.js 자동 탐색)
```

---

## 3. 자주 쓰는 내장 모듈

내장 모듈은 `node:` 접두사를 붙여 import 한다. (npm 패키지와 이름이 겹치는 것을 막아준다)

| 모듈 | 용도 | 예 |
|---|---|---|
| `node:fs/promises` | 파일 읽기/쓰기 | `await readFile(p, 'utf8')`, `writeFile`, `mkdir`, `rm` |
| `node:path` | OS 독립적 경로 조작 | `path.join(dir, 'a.txt')`, `basename`, `extname` |
| `node:http` | HTTP 서버/클라이언트 | `http.createServer(handler)` |
| `node:events` | 이벤트 발행/구독 | `EventEmitter`, `once(emitter, 'event')` |
| `node:crypto` | 해시, 난수, UUID | `crypto.randomUUID()`, `createHash('sha256')` |
| `node:url` | URL 파싱 | 전역 `URL` 클래스로도 충분 |
| `node:test`, `node:assert` | 테스트 | 예제의 모든 테스트 |
| `process` (전역) | 환경 변수, 인자, 종료 | `process.env.PORT`, `process.argv`, `process.exit(1)` |

> 파일 경로를 문자열 덧셈(`dir + '/' + name`)으로 만들지 말자. Windows 에서는 구분자가 `\` 이다. 항상 `path.join` 을 쓴다.

> 에러 종류는 메시지가 아닌 **`err.code`** 로 판별한다: `ENOENT`(파일 없음), `EACCES`(권한 없음), `EADDRINUSE`(포트 사용 중) 등.

---

## 4. 스트림 (Stream) 맛보기

큰 데이터를 **한 번에 메모리에 올리지 않고 조각(chunk) 단위로** 처리하는 추상화이다. HTTP 요청 본문, 파일, 소켓이 모두 스트림이다.

```js
// 요청 본문(req)은 Readable 스트림 → 조각을 모아야 전체 본문이 된다
const chunks = [];
for await (const chunk of req) chunks.push(chunk);   // chunk 는 Buffer (바이트 배열)
const body = Buffer.concat(chunks).toString('utf8');
```

> 한글은 UTF-8 에서 3바이트이다. chunk 경계에서 한 글자가 잘릴 수 있으므로 **조각마다 문자열로 바꾸지 말고 Buffer 를 모두 합친 뒤** 디코딩해야 한다.

---

## 5. `node:http` 로 서버 만들기 ⭐

```js
import http from 'node:http';

const server = http.createServer((req, res) => {
  // req: 요청 정보 (IncomingMessage)
  console.log(req.method, req.url, req.headers['content-type']);

  // res: 응답 작성 (ServerResponse)
  res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify({ message: 'hello' }));    // end() 를 호출해야 응답이 전송된다!
});

server.listen(3000, () => console.log('http://localhost:3000'));
```

모든 요청이 **하나의 핸들러 함수**로 들어온다. 라우팅(어떤 URL 을 어떤 코드가 처리할지)은 직접 해야 한다.

```js
const url = new URL(req.url, 'http://localhost');  // req.url 은 '/memos/3?sort=asc' 같은 경로만 있음
url.pathname;                    // '/memos/3'
url.searchParams.get('sort');    // 'asc'

const match = url.pathname.match(/^\/memos(?:\/(\d+))?$/);
// '/memos'   → match[1] === undefined
// '/memos/3' → match[1] === '3'
// '/other'   → match === null
```

> Express 의 `app.get('/memos/:id', handler)` 가 내부에서 해주는 일이 바로 이것이다.

### REST API 상태 코드 정리

| 코드 | 의미 | 언제 |
|---|---|---|
| 200 OK | 성공 | 조회, 수정 |
| 201 Created | 생성됨 | POST 로 리소스 생성 |
| 204 No Content | 성공, 본문 없음 | DELETE (본문을 보내면 안 됨) |
| 400 Bad Request | 클라이언트 입력 오류 | 검증 실패, 잘못된 JSON |
| 404 Not Found | 리소스 없음 | 없는 id, 없는 경로 |
| 405 Method Not Allowed | 경로는 있는데 메서드가 안 맞음 | `PUT /memos` |
| 413 Payload Too Large | 본문이 너무 큼 | 크기 제한 초과 |
| 500 Internal Server Error | 서버 버그 | 예상하지 못한 예외 |

### 서버를 만들 때 지켜야 할 것

- **모든 요청은 반드시 응답한다.** 예외가 나서 `res.end()` 를 못 하면 클라이언트는 타임아웃까지 기다린다. 핸들러 전체를 `try/catch` 로 감싸자.
- **입력은 절대 믿지 않는다.** 본문이 JSON 이 아닐 수도, `null` 일 수도, 필드 타입이 다를 수도, 수 GB 일 수도 있다.
- **500 에러의 상세 내용은 로그로만.** 스택 트레이스를 클라이언트에 보내면 내부 구조가 노출된다.

### curl 로 테스트하기

```bash
node 04-node-modules/examples/server.js   # 다른 터미널에서 실행해 두고

curl -i localhost:3000/memos
curl -i -X POST localhost:3000/memos -H 'Content-Type: application/json' -d '{"content":"장보기"}'
curl -i localhost:3000/memos/1
curl -i -X DELETE localhost:3000/memos/1
curl -i -X POST localhost:3000/memos -d '{broken'      # 400 이 나와야 함
```

`-i` 옵션은 응답 헤더와 상태 코드까지 보여준다.
