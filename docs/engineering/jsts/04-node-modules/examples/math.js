// ES 모듈: export 로 내보낸 것만 다른 파일에서 import 할 수 있다

// named export — 여러 개 가능, import 할 때 이름이 같아야 한다
export const PI = 3.14159;

export function add(a, b) {
  return a + b;
}

// 모듈 안의 지역 변수: export 하지 않으면 외부에서 접근 불가 (모듈 스코프)
let callCount = 0;

export function multiply(a, b) {
  callCount++;
  return a * b;
}

export const getCallCount = () => callCount;

// default export — 모듈당 하나, import 할 때 아무 이름이나 붙일 수 있다
export default class Calculator {
  sum(...nums) {
    return nums.reduce(add, 0);
  }
}
