// The TypeScript state machine and kept machine on the cases of scripts/machine_diff.py (the table is written out there).
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { stateMachine, type MachineConfig } from '../implementations/typescript/level-3/state-machine/state-machine';
import * as keeper from '../implementations/typescript/level-4/keeper/index';
import { keptMachine } from '../implementations/typescript/level-5/kept-machine/index';

type C = { n: number };
const put = (f: (n: number) => number) => (c: C): void => { c.n = f(c.n) % 1000; };
const config = (): MachineConfig<C> => ({
  initial: 'idle',
  context: { n: 1 },
  states: {
    idle: { entry: put((n) => n + 2), exit: put((n) => n * 2), on: {
      START: { target: 'busy', guard: (c) => c.n % 3 !== 0, action: put((n) => n + 3) },
      PING: { target: 'idle', action: put((n) => n + 1) } } },
    busy: { entry: put((n) => n + 5), exit: put((n) => n * 3), on: {
      STEP: { target: 'busy', guard: (c) => c.n < 500, action: put((n) => n + 7) },
      FINISH: { target: 'done', guard: (c) => c.n % 2 === 0, action: put((n) => n + 1) },
      CANCEL: { target: 'idle' } } },
    done: { entry: put((n) => n + 11) },
  },
});
const { work, cases } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; cases: string[][] };
const plain = cases.map((c) => {
  const m = stateMachine<C>(config());
  return c.map((e) => `${m.send(e).kind === 'ok' ? 'y' : 'n'}:${m.state()}:${m.context().n}`);
});
const kept = cases.map((c, i) => {
  const path = join(work, `ts-${i}.json`);
  keeper.init(path);
  return c.map((e) => {
    const k = keptMachine<C>(path, { free: { approval: false } } as keeper.Rules, 'agent:a', 'm', config()); // read again, as after a restart
    return `${k.send(e).kind === 'ok' ? 'y' : 'n'}:${k.state()}:${k.context().n}:${k.events().length}`;
  });
});
process.stdout.write(JSON.stringify({ plain, kept }));
