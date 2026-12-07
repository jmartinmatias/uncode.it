// The TypeScript toolbox on the cases of scripts/toolbox_diff.py: reads them as JSON, writes the answers as JSON.
// A death: the call runs in a child process (scripts/toolbox_diff_ts_worker.ts), and the tool ends that
// process with process.exit, so nothing after the start is written. Until 29 Nov 2026 it was a worker
// thread; but the keeper's note of who is running a call names a process, and a thread shares its
// process's number, so a dead thread in a live process still looked busy. A process dies whole.
// A case with a "limit" (7 Dec 2026) is run on a log that goes on in a new file after that many
// records, as run_python does with rolled=True in scripts/toolbox_diff.py: another asker's finished
// call is written before every event, and the case ends with "|ok/<roll-overs>" when the log checks
// out and the carry record names the calls of the key.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import * as gate from '../implementations/typescript/level-3/gate/index';
import * as keeper from '../implementations/typescript/level-4/keeper/index';
import { toolbox, history, forget, ToolboxError } from '../implementations/typescript/level-5/toolbox/index';

type Case = { rep: boolean; gated: boolean; events: string[]; limit?: number };
const { work, rules, cases } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; rules: keeper.Rules; cases: Case[] };
const keyed = (path: string) => history(path, rules, 'agent:a').filter((s) => s.key === 'k');

const die = async (path: string, c: Case, now: boolean, limit: number): Promise<void> => {
  const child = spawnSync(process.execPath, [...process.execArgv, join(__dirname, 'toolbox_diff_ts_worker.ts')],
    { input: JSON.stringify({ path, rules, c, now, limit }), encoding: 'utf8' });
  if (child.status !== 7) throw new Error(`the dying call did not die as planned: ${child.status} ${child.stderr}`);
};

/** Whether the carry record of the newest file names, under agent:a and the key k, exactly the
 *  calls of that key that ended before the newest file, each with a file its last record is in;
 *  and whether a toolbox that has read nothing yet tells the same calls as this one. */
function keysHold(path: string): boolean {
  const ended = ['done', 'failed', 'denied'];
  const told = keyed(path).map((s) => `${s.id}:${s.status}`).join();
  forget();
  if (keyed(path).map((s) => `${s.id}:${s.status}`).join() !== told) return false;
  const parts = keeper.parts(path);
  const carry = gate.carried(parts[parts.length - 1]) as { keys?: Record<string, Record<string, [string, number][]>> } | null;
  const named = carry?.keys?.['agent:a']?.k ?? [];
  const here = new Set(gate.requests(rules, parts[parts.length - 1]).filter((q) => ended.includes(q.status)).map((q) => q.id));
  const want = keyed(path).filter((s) => ended.includes(s.status) && !here.has(s.id)).map((s) => s.id).sort().join();
  if ([...new Set(named.map(([id]) => id))].sort().join() !== want) return false;
  // the file named holds the record that ended the call
  return named.every(([id, number]) => gate.requests(rules, parts[number - 1]).some((q) => q.id === id && ended.includes(q.status)));
}

async function main(): Promise<void> {
  const answers: string[][] = [];
  for (const [n, c] of cases.entries()) {
    const rolled = c.limit !== undefined;
    const path = join(work, `ts-${rolled ? 'roll-' : ''}${n}.json`);
    if (rolled) keeper.init(path, c.limit); else keeper.init(path);
    const out: string[] = [];
    for (const [at, e] of c.events.entries()) {
      let made = 0;
      // another asker's finished call between the events: three more records, the first under the same key
      if (rolled) await toolbox(path, rules, 'agent:b', { t: { fn: (a: unknown) => a, rule: 'free' } }).call('t', at, at === 0 ? 'k' : `f${at}`);
      const stories = keyed(path);
      const newest = stories.length ? stories[stories.length - 1].id : null;
      try {
        if (e[0] === 'c' || e[0] === 'k') {
          const now = e[1] === 'Y';
          const [limit, outs] = e.slice(2).split(':');
          if (e[0] === 'k') await die(path, c, now, Number(limit));
          else {
            const box = toolbox(path, rules, 'agent:a', { t: {
              fn: () => { made++; if (outs[made - 1] !== '+') throw new Error('attempt failed'); return made; },
              rule: c.gated ? 'money' : 'free', attempts: Number(limit), repeatable: c.rep, onlyIf: () => now } });
            await box.call('t', null, 'k');
          }
        } else if (e === 'R') {
          toolbox(path, rules, 'agent:a', { t: { fn: () => null, rule: c.gated ? 'money' : 'free', repeatable: c.rep } }).retry('k');
        } else if (newest && (e === 'a' || e === 'd')) keeper.answer(path, rules, e === 'a' ? 'approve' : 'deny', newest, 'person:ana');
        else if (newest && e === 'r+') keeper.resolve(path, rules, newest, 'person:ops', { done: 'it is there' });
        else if (newest && e === 'r-') keeper.resolve(path, rules, newest, 'person:ops', { failed: 'it is not' });
      } catch (err) {
        if (!(err instanceof ToolboxError) && !(err instanceof keeper.KeeperError)) throw err;
      }
      out.push(`${keyed(path).map((s) => s.status).join(',') || '-'}/${e[0] === 'k' ? '?' : made}`);
    }
    if (rolled) out.push(`|${keeper.audit(path, rules).ok && keysHold(path) ? 'ok' : 'BAD'}/${keeper.parts(path).length - 1}`);
    answers.push(out);
  }
  process.stdout.write(JSON.stringify(answers));
}

main();
