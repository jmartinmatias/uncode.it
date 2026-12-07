// The TypeScript keeper on the cases of a log in several files of scripts/keeper_diff.py (run_python_roll
// there is the same in Python): reads them as JSON, writes the answers as JSON.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import * as gate from '../implementations/typescript/level-3/gate/index';
import * as keeper from '../implementations/typescript/level-4/keeper/index';

const { work, rules, rule, reasons, cases } = JSON.parse(readFileSync(0, 'utf8')) as
  { work: string; rules: keeper.Rules; rule: Record<string, string>; reasons: Record<string, string>; cases: { limit: number; recs: string[] }[] };
const two = (n: number): string => String(n).padStart(2, '0');
const answers = cases.map((c, n) => {
  const path = join(work, `ts-roll-${n}.json`);
  keeper.init(path, c.limit);
  const ids: string[] = [], out: string[] = [];
  c.recs.forEach((rec, step) => {
    const kind = rec[0], fields = rec.slice(1).split(':').map(Number);
    const at = `2026-12-07T${two(10 + Math.floor(step / 3600))}:${two(Math.floor(step / 60) % 60)}:${two(step % 60)}Z`;
    const id = kind !== 'a' && fields[0] < ids.length ? ids[fields[0]] : 'f'.repeat(64);
    let answer = 'ok';
    try {
      if (kind === 'a') ids.push(keeper.request(path, rules, `x${fields[1]}`, `request ${fields[0]}`, rule[String(fields[2])], null, at));
      else if (kind === 'p' || kind === 'n') keeper.answer(path, rules, kind === 'p' ? 'approve' : 'deny', id, `x${fields[1]}`, undefined, at);
      else {
        keeper.update(path, (log) => kind === 's' ? gate.start(rules, log, id, at) : kind === 'd' ? gate.done(rules, log, id, at) : gate.fail(rules, log, id, at, 'it failed'), undefined, rules);
      }
    } catch (err) {
      if (!(err instanceof keeper.KeeperError)) throw err;
      const text = err.message, plain = text.replace('gate: ', '');
      answer = text.includes('no request starts with') ? 'unknown' : Object.prototype.hasOwnProperty.call(reasons, plain) ? reasons[plain] : text;
    }
    const newest = keeper.load(path, true), carry = gate.carried(newest);
    out.push(`${answer}/${carry ? carry.file : 0}/${newest.length}`);
  });
  const ends = new Map(keeper.requests(path, rules).map((q) => [q.id, q.status as string]));
  if (!keeper.audit(path, rules).ok || ends.size !== ids.length) out.push('the files do not check out');
  return [...out, '|', ...ids.map((id) => ends.get(id) ?? 'none')];
});
process.stdout.write(JSON.stringify(answers));
