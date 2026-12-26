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
  const ids: string[] = [], out: string[] = [], past = new keeper.Past(path);
  c.recs.forEach((rec, step) => {
    const kind = rec[0], fields = rec.slice(1).split(':').map(Number);
    const at = `2026-12-07T${two(10 + Math.floor(step / 3600))}:${two(Math.floor(step / 60) % 60)}:${two(step % 60)}Z`;
    const id = kind !== 'a' && fields[0] < ids.length ? ids[fields[0]] : 'f'.repeat(64);
    let answer = 'ok';
    try {
      if (kind === 'a') ids.push(keeper.request(path, rules, `x${fields[1]}`, `request ${fields[0]}`, rule[String(fields[2])], { key: `k${fields[0] % 3}`, machine: 'm' }, at));
      else if (kind === 'p' || kind === 'n') keeper.answer(path, rules, kind === 'p' ? 'approve' : 'deny', id, `x${fields[1]}`, undefined, at);
      else {
        // a request that ended in an older file is judged by the carry record that names it, as in the keeper's own act and resolve
        const judge = (log: Parameters<typeof past.startsWith>[0]) => past.startsWith(log, id)[0]?.by ?? log;
        keeper.update(path, (log) => kind === 's' ? gate.start(rules, judge(log), id, at) : kind === 'd' ? gate.done(rules, judge(log), id, at) : gate.fail(rules, judge(log), id, at, 'it failed'), undefined, rules);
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
  out.push('|', ...ids.map((id) => ends.get(id) ?? 'none'));
  // what the walk back finds: each request asked with a key and the file it ended in, each machine
  const newest = keeper.load(path, true), whos = ['x1', 'x2', 'x3'];
  const named = new Map<string, number>(), asker = new Map<string, string>();
  for (const who of whos) {
    for (const key of ['k0', 'k1', 'k2']) {
      for (const [id, number] of past.keyed(newest, who, key)) {
        if (named.has(id) || !ids.includes(id) || key !== `k${ids.indexOf(id) % 3}` || past.where(newest, id) !== number) out.push('a wrong key');
        named.set(id, number);
        asker.set(id, who);
      }
    }
  }
  out.push('|', ...ids.flatMap((id, i) => named.has(id) ? [`${i}:${named.get(id)}`] : []), '|');
  for (const who of whos) {
    const m = past.lastStep(newest, who, 'm');
    if (m === null) continue;
    if (asker.get(m.last) !== who || named.get(m.last) !== m.file || ends.get(m.last) !== 'done') out.push('a wrong last step');
    out.push(`${who.slice(1)}:${m.file}:${past.steps(newest, who, 'm')}`);
  }
  // and what the newest carry record itself names
  const ended = ((gate.carried(newest) as unknown as { ended: { id: string }[] } | null)?.ended ?? []).map((row) => row.id);
  out.push('|', ...ids.flatMap((id, i) => ended.includes(id) ? [String(i)] : []));
  if (new Set(ended).size !== ended.length || !ended.every((id) => ids.includes(id))) out.push('a wrong ended');
  return out;
});
process.stdout.write(JSON.stringify(answers));
