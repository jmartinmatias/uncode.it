// The TypeScript state machine and kept machine on the cases of scripts/machine_diff.py (the table is written out there).
// With "limits" (7 Dec 2026) the cases are run by the kept machine alone, on a log that goes on in a new
// file after that many records, as run_python_roll does there: another writer's finished request before
// every second event, every third event under a key and sent twice, and each case ends with
// "|ok/<roll-overs>" when the log checks out and the carry record holds the machine.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { stateMachine, type MachineConfig } from '../implementations/typescript/level-3/state-machine/state-machine';
import * as gate from '../implementations/typescript/level-3/gate/index';
import * as keeper from '../implementations/typescript/level-4/keeper/index';
import { keptMachine, forget } from '../implementations/typescript/level-5/kept-machine/index';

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
const { work, cases, limits } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; cases: string[][]; limits?: number[] };
const RULES = { free: { approval: false } } as keeper.Rules;

/** Whether the carry record of the newest file counts the steps of the machine m of agent:a rightly
 *  and names a last step that is done in the file it names; and whether a kept machine that has
 *  read nothing yet stands where this one stands. */
function carryHolds(path: string, state: string, n: number, steps: number): boolean {
  forget();
  const again = keptMachine<C>(path, RULES, 'agent:a', 'm', config());
  if (again.state() !== state || again.context().n !== n) return false;
  const parts = keeper.parts(path);
  const done = (log: keeper.RequestInfo[] | undefined): string[] => (log ?? []).filter((q) => q.who === 'agent:a' && q.status === 'done'
    && typeof q.data === 'object' && q.data !== null && (q.data as { machine?: unknown }).machine === 'm').map((q) => q.id);
  const rows = parts.map((log) => gate.requests(RULES, log)), newest = rows[rows.length - 1];
  const carry = gate.carried(parts[parts.length - 1]) as { machines?: Record<string, Record<string, { last: string; file: number; steps: number }>> } | null;
  const m = carry?.machines?.['agent:a']?.m;
  if (m === undefined) return done(newest).length === steps && !rows.slice(0, -1).some((log) => done(log).length > 0);
  return m.steps + done(newest).length === steps && done(rows[m.file - 1]).includes(m.last) && !rows.slice(m.file, -1).some((log) => done(log).length > 0);
}

if (limits) {
  const kept = cases.map((c, i) => {
    const path = join(work, `ts-roll-${i}.json`);
    keeper.init(path, limits[i]);
    let k = keptMachine<C>(path, RULES, 'agent:a', 'm', config());
    const out = c.map((e, j) => {
      if (j % 2) keeper.act(path, RULES, keeper.request(path, RULES, 'agent:b', 'note', 'free'), () => null);
      k = keptMachine<C>(path, RULES, 'agent:a', 'm', config()); // made again from the files, as after a restart
      const ok = k.send(e, null, j % 3 === 0 ? `e${j}` : null).kind === 'ok';
      if (j % 3 === 0) k.send(e, null, `e${j}`); // the same event again under its key: not sent twice
      return `${ok ? 'y' : 'n'}:${k.state()}:${k.context().n}:${k.events().length}`;
    });
    const good = keeper.audit(path, RULES).ok && carryHolds(path, k.state(), k.context().n, k.events().length);
    return [...out, `|${good ? 'ok' : 'BAD'}/${keeper.parts(path).length - 1}`];
  });
  process.stdout.write(JSON.stringify({ plain: [], kept }));
  process.exit(0);
}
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
