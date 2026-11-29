// The TypeScript store on the cases of scripts/store_diff.py.
import { readFileSync } from 'node:fs';
import { store } from '../implementations/typescript/level-3/store/store';

type Case = { cap: number; init: number; ops: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
process.stdout.write(JSON.stringify(cases.map((c) => {
  const s = store<number>(c.init, { maxHistory: c.cap });
  let told = 0;
  s.subscribe(() => { told++; });
  return c.ops.map((op) => {
    if (op[0] === 's') s.set(Number(op.slice(1))); else if (op === 'u') s.undo(); else s.redo();
    return `${s.get()}/${told}`;
  });
})));
