// The TypeScript keeper's clock on the cases of scripts/clock_diff.py.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as keeper from '../implementations/typescript/level-4/keeper/index';

const { work, cases } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; cases: string[][] };
const rules = { free: { approval: false } } as keeper.Rules;
process.stdout.write(JSON.stringify(cases.map((c, n) => {
  const path = join(work, `ts-${n}.json`);
  keeper.init(path);
  for (const at of c) keeper.request(path, rules, 'agent:a', 'note', 'free', null, at);
  return keeper.requests(path, rules).map((q) => q.when);
})));
