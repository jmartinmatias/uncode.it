// The TypeScript worker on the cases of scripts/worker_diff.py: tasks the test ends by hand, oldest running first.
import { readFileSync } from 'node:fs';
import { worker } from '../implementations/typescript/level-3/worker/worker';

type Case = { limit: number; events: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const settle = async (): Promise<void> => { for (let i = 0; i < 8; i++) await new Promise((r) => setTimeout(r, 0)); };

async function one(c: Case): Promise<string[]> {
  const running: { end: (ok: boolean) => void }[] = [];
  const w = worker<number, number>((t) => new Promise<number>((resolve, reject) => {
    const me = { end: (ok: boolean) => { running.splice(running.indexOf(me), 1); if (ok) resolve(t); else reject(new Error('failed')); } };
    running.push(me);
  }), { concurrency: c.limit, retries: 0 });
  let rejected = 0;
  const row: string[] = [];
  for (const e of c.events) {
    if (e === 'start') w.start();
    else if (e === 'stop') void w.stop();
    else if (e === 'kill') { w.kill(); running.length = 0; }
    else if (e[0] === 's') void w.submit(Number(e.slice(1))).then((r) => {
      if (r.kind !== 'ok' && /stopped|killed/.test(String((r as { error: unknown }).error))) rejected++;
    });
    else if ((e === 'ok' || e === 'fail') && running.length) running[0].end(e === 'ok');
    await settle();
    const m = w.metrics();
    row.push(`${w.status()}/${m.pending}/${running.length}/${m.completed}/${m.failed}/${rejected}`);
  }
  w.kill();
  await settle();
  return row;
}

(async () => {
  const rows: string[][] = [];
  for (const c of cases) rows.push(await one(c));
  process.stdout.write(JSON.stringify(rows));
})();
