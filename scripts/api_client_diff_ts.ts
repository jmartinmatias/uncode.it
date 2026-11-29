// The TypeScript api-client on the cases of scripts/api_client_diff.py.
import { readFileSync } from 'node:fs';
import { apiClient } from '../implementations/typescript/level-3/api-client/api-client';

type Case = { k: number; retries: number; calls: number; answers: string; base: string; path: string };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const said = (e: { code: string; status?: number }) =>
  e.code === 'HTTP_ERROR' ? ((e.status ?? 0) < 500 ? 'client' : 's')
    : ({ NETWORK_ERROR: 'n', TIMEOUT: 't', CIRCUIT_OPEN: 'refused' } as Record<string, string>)[e.code] ?? `?${e.code}`;
(async () => {
  const out: { calls: string; url: string | null }[] = [];
  for (const c of cases) {
    const answers = c.answers.split('');
    let tries = 0; let url: string | null = null;
    const fetch = async (u: string): Promise<Response> => {
      tries++; url = u;
      const a = answers.shift() ?? 'o';
      if (a === 'n') throw new TypeError('fetch failed');
      if (a === 't') return new Promise<Response>(() => {});
      const status = { o: 200, c: 404, s: 503 }[a as 'o' | 'c' | 's'];
      return new Response(JSON.stringify({ v: 1 }), { status, headers: { 'content-type': 'application/json' } });
    };
    const client = apiClient(c.base, {
      fetch, timeoutMs: 5, retryOptions: { maxAttempts: c.retries + 1, delayMs: 0 },
      ...(c.k ? { circuitBreaker: { failureThreshold: c.k, resetTimeMs: 1e9 } } : {}),
    });
    const parts: string[] = []; let first: string | null = null;
    for (let i = 0; i < c.calls; i++) {
      const before = tries;
      const r = await client.get(i === 0 ? c.path : '/again');
      parts.push(`${r.kind === 'ok' ? 'ok' : said(r.error)}${tries - before}`);
      if (i === 0) first = url;
    }
    out.push({ calls: parts.join(','), url: first });
  }
  process.stdout.write(JSON.stringify(out));
})();
