// The TypeScript task engine on the cases of scripts/task_engine_diff.py.
import { readFileSync } from 'node:fs';
import { taskEngine } from '../implementations/typescript/level-4/task-engine/task-engine';

type Case = { retries: number; steps: { deps: number[]; fails: number }[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const tries: string[] = []; const succeeded = new Set<number>();
    const e = taskEngine({ concurrency: 1, retries: c.retries });
    const steps = c.steps.map((s, i) => {
      let count = 0;
      return { name: `s${i}`, dependsOn: s.deps.map((d) => `s${d}`), fn: () => {
        tries.push(`t${i}`); count++;
        if (count <= s.fails) throw new Error('not yet');
        succeeded.add(i); return i;
      } };
    });
    try { e.define('w', steps); } catch { out.push('refused'); continue; }
    const r = await e.run('w', {});
    const ends = c.steps.map((_, i) => (succeeded.has(i) ? 'd' : tries.includes(`t${i}`) ? 'f' : '-')).join('');
    out.push(`${tries.join(',')}|${ends}|${r.kind === 'ok' ? 'ok' : 'failed'}`);
  }
  process.stdout.write(JSON.stringify(out));
})();
