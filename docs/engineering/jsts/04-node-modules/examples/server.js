/**
 * 04장 HTTP 예제. node:http 만으로 만드는 메모 REST API
 *
 * GET    /memos       메모 목록
 * POST   /memos       메모 생성   body: { "content": "..." }
 * GET    /memos/:id   메모 하나 조회
 * DELETE /memos/:id   메모 삭제
 *
 * 실행: node 04-node-modules/examples/server.js
 */
import http from 'node:http';

const MAX_BODY_BYTES = 1024 * 1024; // 1MB. 요청 본문 크기는 반드시 제한해야 한다

/** JSON 응답을 보내는 헬퍼 */
function send(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

/**
 * 요청 본문을 모두 읽어 JSON으로 파싱한다.
 * req는 Readable 스트림이라 데이터가 조각(chunk)으로 나뉘어 들어온다.
 * JSON이 잘못되면 SyntaxError를 던진다.
 */
async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) throw new RangeError('본문이 너무 큽니다');
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

/**
 * 메모 서버를 만든다. listen()은 호출하는 쪽에서 한다. (테스트에서 포트를 자유롭게 정하기 위해)
 * 메모 저장소는 서버마다 독립적이어야 한다.
 */
export function createMemoServer() {
  const memos = new Map();
  let nextId = 1;

  return http.createServer(async (req, res) => {
    try {
      const { pathname } = new URL(req.url, 'http://localhost');
      // /memos 또는 /memos/123 에 매칭. 숫자 부분은 match[1]
      const match = pathname.match(/^\/memos(?:\/(\d+))?$/);
      if (!match) return send(res, 404, { error: 'Not Found' });

      const id = match[1] === undefined ? null : Number(match[1]);

      if (id === null) {
        if (req.method === 'GET') return send(res, 200, [...memos.values()]);
        if (req.method === 'POST') {
          const body = await readJson(req);
          if (typeof body?.content !== 'string' || body.content.trim() === '') {
            return send(res, 400, { error: 'content는 비어있지 않은 문자열이어야 합니다' });
          }
          const memo = {
            id: nextId++,
            content: body.content.trim(),
            createdAt: new Date().toISOString(),
          };
          memos.set(memo.id, memo);
          return send(res, 201, memo);
        }
        return send(res, 405, { error: 'Method Not Allowed' });
      }

      const memo = memos.get(id);
      if (!memo) return send(res, 404, { error: '메모를 찾을 수 없습니다' });
      if (req.method === 'GET') return send(res, 200, memo);
      if (req.method === 'DELETE') {
        memos.delete(id);
        res.writeHead(204).end();
        return;
      }
      return send(res, 405, { error: 'Method Not Allowed' });
    } catch (err) {
      if (err instanceof SyntaxError) return send(res, 400, { error: '잘못된 JSON 형식입니다' });
      if (err instanceof RangeError) return send(res, 413, { error: err.message });
      console.error(err);
      return send(res, 500, { error: 'Internal Server Error' });
    }
  });
}

// 이 파일을 직접 실행했을 때만 서버를 띄운다 (import 될 때는 실행 안 됨). Node 24.2+
if (import.meta.main) {
  const port = Number(process.env.PORT ?? 3000);
  createMemoServer().listen(port, () => {
    console.log(`메모 서버 실행 중: http://localhost:${port}/memos`);
  });
}
