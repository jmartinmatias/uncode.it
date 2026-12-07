// The TypeScript worker of scripts/measure.py: times the chain, the gate, the keeper and the
// toolbox on one log and writes one line of JSON. Started by the driver; see its head for the method.
import { closeSync, copyFileSync, existsSync, fdatasyncSync, openSync, readFileSync, statSync, unlinkSync } from 'node:fs';
import { join } from 'node:path';
import * as chain from '../../implementations/typescript/level-1/chain/index';
import * as gate from '../../implementations/typescript/level-3/gate/index';
import * as keeper from '../../implementations/typescript/level-4/keeper/index';
import { toolbox } from '../../implementations/typescript/level-5/toolbox/index';

const SLOW = 30, VERY_SLOW = 300, WHO = 'agent:a';
const flag = (name: string): string => {
  const at = process.argv.indexOf('--' + name);
  return at < 0 ? '' : process.argv[at + 1] ?? '';
};
const logFile = flag('log'), work = flag('work'), tmpfs = flag('tmpfs');
const rules = JSON.parse(readFileSync(flag('rules'), 'utf8')) as keeper.Rules;
const runsAsked = Number(flag('runs') || 7), warmupsAsked = Number(flag('warmups') || 2), budget = Number(flag('budget') || 0);
const only = flag('only') ? new Set(flag('only').split(',')) : null;

type Timing = { runs: number[]; median: number; min: number; max: number; warmups: number; [more: string]: unknown };
type Outcome = Timing | { fault: string } | { skipped: string };

const whenOf = (i: number): string => new Date(Date.UTC(2026, 0, 1) + i * 1000).toISOString().replace(/\.\d+Z$/, 'Z');
const median = (xs: number[]): number => {
  const s = [...xs].sort((a, b) => a - b), mid = s.length >> 1;
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
};

async function timed(fn: () => unknown, setup?: () => void): Promise<Timing> {
  const once = async (): Promise<number> => {
    if (setup) setup();
    const t = process.hrtime.bigint();
    await fn();
    return Number(process.hrtime.bigint() - t) / 1e9;
  };
  let runs = runsAsked, warmups = warmupsAsked;
  let times: number[];
  const first = await once();
  if (first > VERY_SLOW || (warmups === 0 && runs === 1)) {
    times = [first];
    warmups = 0;
  } else if (warmups === 0) {
    times = [first];
    for (let i = 1; i < runs; i++) times.push(await once());
  } else {
    if (first > SLOW) {
      runs = Math.min(runs, 3);
      warmups = 1;
    }
    for (let i = 1; i < warmups; i++) await once();
    times = [];
    for (let i = 0; i < runs; i++) times.push(await once());
  }
  return { runs: times, median: median(times), min: Math.min(...times), max: Math.max(...times), warmups };
}

// fdatasync, not fsync: the bricks call fsync, and only fsync is counted by strace.
function copySynced(from: string, to: string): void {
  copyFileSync(from, to);
  const fd = openSync(to, 'r');
  try {
    fdatasyncSync(fd);
  } finally {
    closeSync(fd);
  }
}

function expect(got: unknown, want: unknown, what: string): void {
  if (got !== want) throw new Error(`${what}: got ${String(got)}, expected ${String(want)}`);
}

async function main(): Promise<number> {
  const began = Date.now();
  const out: Record<string, Outcome> = {};
  const verdict = keeper.audit(logFile, rules);
  if (!verdict.ok) {
    console.log(JSON.stringify({ fault: `audit refused the log: ${JSON.stringify(verdict)}` }));
    return 1;
  }
  const log = keeper.load(logFile);
  const n = log.length;
  const data = { tool: 'note', args: { text: 'measured' }, key: 'm' };
  const entry = { who: WHO, what: 'note', rule: 'free', when: whenOf(n), detail: { kind: 'request', data } };
  const run = async (name: string, fn: () => unknown, setup?: () => void): Promise<void> => {
    if (only && !only.has(name)) return;
    if (budget && (Date.now() - began) / 1000 > budget) {
      out[name] = { skipped: `the ${budget.toFixed(0)} s given to this language at this length were used up` };
      return;
    }
    try {
      out[name] = await timed(fn, setup);
    } catch (e) {
      out[name] = { fault: `${(e as Error).name}: ${(e as Error).message}` };
    }
  };
  await run('chain.append', () => expect(chain.append(log, entry).length, n + 1, 'length after append'));
  await run('chain.verify', () => expect(chain.verify(log), true, 'verify'));
  await run('gate.request', () => expect(gate.request(rules, log, WHO, 'note', 'free', whenOf(n), data).length, n + 1, 'length after request'));
  for (const [name, folder] of [['keeper', work], ['keeper.tmpfs', tmpfs]]) {
    if (!folder) continue;
    const path = join(folder, `ts-${n}.json`);
    const fresh = (): void => copySynced(logFile, path);
    if (name === 'keeper') {
      fresh();
      await run('keeper.load', () => expect(keeper.load(path).length, n, 'length loaded'));
    }
    const op = name === 'keeper' ? 'keeper.request' : 'keeper.request.tmpfs';
    await run(op, () => expect(keeper.request(path, rules, WHO, 'note', 'free', data).length, 64, 'id length'), fresh);
    const got = out[op];
    if (got && 'runs' in got) {
      got.file_bytes_before = statSync(logFile).size;
      got.file_bytes_after = statSync(path).size;
      expect(keeper.load(path).length, n + 1, "length after the keeper's request");
    }
    if (name === 'keeper') {
      const box = toolbox(path, rules, WHO, { note: { fn: () => ({ ok: true }), rule: 'free' } });
      let count = 0;
      await run('toolbox.call', async () => expect((await box.call('note', { text: 'measured' }, `m-${++count}`)).status, 'done', 'status of the call'), fresh);
    }
    for (const left of [path, path + '.lock']) if (existsSync(left)) unlinkSync(left);
  }
  console.log(JSON.stringify({ records: n, ops: out }));
  return 0;
}

main().then((code) => process.exit(code));
