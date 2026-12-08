// Servidor de dados de exemplo do Posto Perto. Serve a pasta fixtures/ (a saída do
// pipeline em tools/pipeline) com CORS, para o app em desenvolvimento e nos testes.
// Em produção o app lê o GitHub Pages (DATA_BASE_URL); este servidor não é usado lá.
// `test` e `verify` sobem este arquivo sozinhos; `bun server.ts` sobe à mão.

const PORT = 8787;
const RAIZ = `${import.meta.dir}/fixtures`;
const CORS = { "access-control-allow-origin": "*", "access-control-allow-methods": "GET, OPTIONS" };

Bun.serve({
  hostname: "127.0.0.1",
  port: PORT,
  async fetch(req) {
    const { pathname } = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
    if (pathname === "/health") return new Response("ok", { headers: CORS });
    if (pathname.includes("..") || req.method !== "GET") return new Response("nope", { status: 404, headers: CORS });
    const arquivo = Bun.file(`${RAIZ}${pathname}`);
    if (!(await arquivo.exists())) return new Response("não encontrado", { status: 404, headers: CORS });
    return new Response(arquivo, { headers: { ...CORS, "content-type": "application/json; charset=utf-8" } });
  },
});
console.log(`server.ts: http://127.0.0.1:${PORT}`);
