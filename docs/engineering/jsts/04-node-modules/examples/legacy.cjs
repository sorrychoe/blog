// CommonJS 모듈 (.cjs). 오래된 Node 코드와 많은 npm 패키지가 이 방식으로 작성되어 있다.
// package.json 에 "type": "module" 이 있어도 확장자가 .cjs 면 CommonJS 로 해석된다.

function greet(name) {
  return `안녕하세요, ${name}님 (from CommonJS)`;
}

// module.exports 에 할당한 값이 require() 의 반환값이 된다
module.exports = { greet, filename: __filename.split('/').pop() };
