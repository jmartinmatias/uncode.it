// The TypeScript keeper's slips on the cases of scripts/slips_diff.py: reads them as JSON, writes the logs as JSON.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as keeper from '../implementations/typescript/level-4/keeper/index';

const { work, cases, at } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; cases: string[][]; at: string };
const rules = { free: { approval: false } } as keeper.Rules;
const slip = (k: number) => ({ who: `agent:${k}`, what: `job ${k}`, rule: 'free', data: { k } });
const ids = [0, 1, 2, 3, 4, 5].map((k) => { const s = slip(k); return keeper.submit(join(work, 'ts-names'), s.who, s.what, s.rule, s.data, at); });
const logs = cases.map((c, n) => {
  const path = join(work, `ts-${n}.json`), inbox = join(work, `ts-${n}-inbox`);
  keeper.init(path);
  const out: string[][] = [];
  for (const op of c) {
    if (op === 'i') {
      keeper.ingest(path, rules, inbox);
      out.push(keeper.requests(path, rules).map((q) => (q.data as { slip: string }).slip));
    } else {
      const s = slip(Number(op.slice(1)));
      keeper.submit(inbox, s.who, s.what, s.rule, s.data, at);
    }
  }
  return out;
});
process.stdout.write(JSON.stringify({ ids, logs }));
