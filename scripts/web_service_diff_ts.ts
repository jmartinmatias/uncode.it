// The TypeScript web-service on the cases of scripts/web_service_diff.py.
import { readFileSync } from 'node:fs';
import { webService, ServiceStartError, ServiceStopError } from '../implementations/typescript/level-5/web-service/web-service';

type Case = { start: string[]; stop: string[]; ops: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const calls: string[] = [];
    const unwell = new Set<number>();
    const parts = c.start.map((_, i) => {
      const n = { s: 0, x: 0 };
      const go = (kind: 's' | 'x', word: string) => {
        const k = n[kind]++;
        calls.push(`${kind}${i}`);
        if (word[k] === '1') throw new Error(`${kind}${i} fails`);
      };
      return { name: `part${i}`, start: () => go('s', c.start[i]!), stop: () => go('x', c.stop[i]!), healthy: () => !unwell.has(i) };
    });
    const svc = webService({ name: 'diff', organs: parts });
    const said: string[] = [];
    for (const op of c.ops) {
      if (op === 'start' || op === 'stop') {
        try { await svc[op](); said.push('ok'); } catch (e) {
          if (e instanceof ServiceStartError || e instanceof ServiceStopError) said.push('fail'); else throw e;
        }
      } else if (op === 'health') said.push(svc.health().status);
      else { (op.startsWith('sick') ? unwell.add(Number(op.slice(4))) : unwell.delete(Number(op.slice(4)))); said.push('-'); }
    }
    out.push(`${said.join(' ')} | ${calls.join(' ')}`);
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
