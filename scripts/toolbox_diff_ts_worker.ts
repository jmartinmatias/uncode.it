// One call of scripts/toolbox_diff_ts.ts whose tool dies: process.exit ends this child process, as a death would.
import { readFileSync } from 'node:fs';
import { toolbox } from '../implementations/typescript/level-5/toolbox/index';

const { path, rules, c, now, limit } = JSON.parse(readFileSync(0, 'utf8'));
const box = toolbox(path, rules, 'agent:a', { t: {
  fn: () => { process.exit(7); }, rule: c.gated ? 'money' : 'free', attempts: limit, repeatable: c.rep, onlyIf: () => now } });
// When the call never reaches the tool (refused, waiting, or left as it is), the process ends as planned all the same.
box.call('t', null, 'k').catch(() => undefined).finally(() => process.exit(7));
