// The TypeScript api-gateway on the cases of scripts/gateway_diff.py.
import { readFileSync } from 'node:fs';
import { apiGateway } from '../implementations/typescript/level-4/api-gateway/api-gateway';

type Req = { t: number; client: number; user: number | null; get: boolean; path: number } | null;
type Case = { max: number; window: number; ops: Req[] };
const PATHS = ['/health', '/a', '/b', '/boom', '/missing'];
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    let clock = 0;
    const g = apiGateway({ rateLimit: { windowMs: c.window * 1000, max: c.max }, cacheTtlMs: 1e12, now: () => clock * 1000,
      auth: { validate: (r: { headers: Record<string, string> }) => Boolean(r.headers.authorization) } } as any);
    for (const p of [1, 2, 3]) for (const m of ['GET', 'POST']) {
      g.route(m, PATHS[p], async (r) => {
        if (p === 3) { if (r.method === 'GET') return { status: 500, headers: {}, body: 'down' }; throw new Error('boom'); }
        return { status: 200, headers: {}, body: `${p}:${r.headers.authorization.slice('Bearer u'.length)}` };
      });
    }
    await g.start();
    const said: string[] = [];
    for (const op of c.ops) {
      if (op === null) { await g.stop(); said.push('-'); continue; }
      clock = op.t;
      const headers: Record<string, string> = {};
      if (op.user !== null) headers.authorization = `Bearer u${op.user}`;
      const r = await g.handleRequest({ method: op.get ? 'GET' : 'POST', path: PATHS[op.path], headers, clientId: `c${op.client}` });
      const hit = r.headers['X-Cache'] === 'HIT' || r.headers['x-cache'] === 'HIT';
      said.push(r.status === 200 && op.path === 0 ? 'health' : r.status === 200 ? `${hit ? 'hit' : 'miss'}:${r.body}` : `${r.status}${hit ? '+hit' : ''}`);
    }
    await g.stop().catch(() => {});
    out.push(said.join(' '));
  }
  // Exit only once the output is written: a pipe takes 64 KB at a time.
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
