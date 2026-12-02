// 04장 개념 예제. 실행: node 04-node-modules/examples/main.js
//                   (환경 변수 예제) APP_NAME=demo node 04-node-modules/examples/main.js

// ── 1. import 문법 ──
import Calculator, { add, multiply, PI as CIRCLE_PI, getCallCount } from './math.js'; // 확장자 .js 필수!
import * as math from './math.js'; // 네임스페이스 import
import legacy from './legacy.cjs'; // ESM 에서 CommonJS 모듈 import 가능 (module.exports 가 default 로)

// ── 2. Node 내장 모듈은 node: 접두사로 ──
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { EventEmitter } from 'node:events';

console.log('── 1. 모듈 ──');
console.log('add(1, 2) =', add(1, 2), '/ PI =', CIRCLE_PI);
console.log('new Calculator().sum(1,2,3) =', new Calculator().sum(1, 2, 3));
multiply(2, 3);
math.multiply(4, 5);
console.log('callCount =', getCallCount(), '← 같은 모듈 인스턴스를 공유 (모듈은 한 번만 실행된다)');
console.log('math 네임스페이스 키:', Object.keys(math));
console.log(legacy.greet('kim'), legacy.filename);

console.log('\n── 2. 현재 파일 위치 (ESM 에는 __dirname 이 없다) ──');
console.log('import.meta.dirname  =', path.relative(process.cwd(), import.meta.dirname) || '.');
console.log('import.meta.filename =', path.basename(import.meta.filename));

console.log('\n── 3. path: OS 에 맞는 경로 다루기 ──');
const file = path.join(import.meta.dirname, 'server.js');
console.log('join     :', path.relative(process.cwd(), file));
console.log('basename :', path.basename(file), '/ extname:', path.extname(file));
console.log('parse    :', path.parse('/var/log/app.log'));

console.log('\n── 4. fs/promises: 파일 읽고 쓰기 ──');
const tmpFile = path.join(os.tmpdir(), `jsts-demo-${process.pid}.json`);
await fs.writeFile(tmpFile, JSON.stringify({ hello: 'world' }));
const content = JSON.parse(await fs.readFile(tmpFile, 'utf8'));
console.log('읽은 내용:', content);
await fs.rm(tmpFile);
try {
  await fs.readFile('/no/such/file');
} catch (err) {
  console.log('없는 파일:', err.code); // ENOENT — 에러 종류는 err.code 로 판별
}

console.log('\n── 5. process: 환경 변수와 실행 정보 ──');
console.log('APP_NAME =', process.env.APP_NAME ?? '(설정 안 됨)');
console.log('Node 버전:', process.version, '/ 플랫폼:', process.platform);
console.log('argv:', process.argv.slice(2), '← node main.js a b 처럼 인자를 넘겨보세요');

console.log('\n── 6. EventEmitter: Node 의 많은 객체(서버, 스트림)가 이것을 상속한다 ──');
const bus = new EventEmitter();
bus.on('order', (id) => console.log(`주문 ${id} 수신 → 메일 발송`));
bus.on('order', (id) => console.log(`주문 ${id} 수신 → 재고 차감`));
bus.emit('order', 42);
