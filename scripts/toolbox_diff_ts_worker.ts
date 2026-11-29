// One call of scripts/toolbox_diff_ts.ts whose tool dies: process.exit in a worker thread ends the thread only.
import { workerData } from 'node:worker_threads';
import { toolbox } from '../implementations/typescript/level-5/toolbox/index';

const { path, rules, c, now, limit } = workerData;
const box = toolbox(path, rules, 'agent:a', { t: {
  fn: () => { process.exit(0); }, rule: c.gated ? 'money' : 'free', attempts: limit, repeatable: c.rep, onlyIf: () => now } });
box.call('t', null, 'k').catch(() => undefined).finally(() => process.exit(0));
