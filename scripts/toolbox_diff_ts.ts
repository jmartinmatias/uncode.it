// The TypeScript toolbox on the cases of scripts/toolbox_diff.py: reads them as JSON, writes the answers as JSON.
// A death: the call runs in a child process (scripts/toolbox_diff_ts_worker.ts), and the tool ends that
// process with process.exit, so nothing after the start is written. Until 29 Nov 2026 it was a worker
// thread; but the keeper's note of who is running a call names a process, and a thread shares its
// process's number, so a dead thread in a live process still looked busy. A process dies whole.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import * as keeper from '../implementations/typescript/level-4/keeper/index';
import { toolbox, history, ToolboxError } from '../implementations/typescript/level-5/toolbox/index';

type Case = { rep: boolean; gated: boolean; events: string[] };
const { work, rules, cases } = JSON.parse(readFileSync(0, 'utf8')) as { work: string; rules: keeper.Rules; cases: Case[] };
const keyed = (path: string) => history(path, rules, 'agent:a').filter((s) => s.key === 'k');

const die = async (path: string, c: Case, now: boolean, limit: number): Promise<void> => {
  const child = spawnSync(process.execPath, [...process.execArgv, join(__dirname, 'toolbox_diff_ts_worker.ts')],
    { input: JSON.stringify({ path, rules, c, now, limit }), encoding: 'utf8' });
  if (child.status !== 7) throw new Error(`the dying call did not die as planned: ${child.status} ${child.stderr}`);
};

async function main(): Promise<void> {
  const answers: string[][] = [];
  for (const [n, c] of cases.entries()) {
    const path = join(work, `ts-${n}.json`);
    keeper.init(path);
    const out: string[] = [];
    for (const e of c.events) {
      let made = 0;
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
    answers.push(out);
  }
  process.stdout.write(JSON.stringify(answers));
}

main();
