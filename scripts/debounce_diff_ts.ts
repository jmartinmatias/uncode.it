// The TypeScript debounce on the cases of scripts/debounce_diff.py.
import { TICK_MS, now, reset, runOut, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { debounce } from '../implementations/typescript/level-1/debounce/index';

type Case = { d: number; leading: boolean; events: [string, number, number][] };

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) {
    reset();
    const fired: string[] = [];
    const f = debounce((a: number) => { fired.push(`${a}@${now()}`); }, c.d * TICK_MS, { leading: c.leading });
    for (const [kind, t, a] of c.events) {
      await runTo(t);
      if (kind === 'c') f(a); else if (kind === 'x') f.cancel(); else f.flush();
    }
    await runOut();
    rows.push(fired.join(' ') || '-');
  }
  process.stdout.write(JSON.stringify(rows));
})();
