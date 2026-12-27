// The TypeScript gate on the cases of scripts/gate_diff.py: reads them as JSON, writes the answers as JSON.
// Each event is added to the log as a raw record and kept only if the gate's own audit accepts the log,
// so every event, even one the public calls cannot make (a start by someone else), goes through the gate's step.
import { readFileSync } from 'node:fs';
import { head } from '../implementations/typescript/level-1/chain/index';
import { add, make } from '../implementations/typescript/level-2/record/index';
import * as gate from '../implementations/typescript/level-3/gate/index';

const words: Record<string, string> = { a: 'approve', d: 'deny', c: 'check', s: 'start', o: 'done', f: 'fail' };
const kinds: Record<string, string> = { a: 'approval', d: 'denial', c: 'check', s: 'start', o: 'done', f: 'failure' };
const when = (i: number): string => `2026-11-28T10:${String(Math.floor(i / 60)).padStart(2, '0')}:${String(i % 60).padStart(2, '0')}Z`;
// With keys (13 Dec 2026): `sig` is the request's signature and `sigs` one per event, null for none.
const cases = JSON.parse(readFileSync(0, 'utf8')) as { rules: gate.Rules; events: string[]; sig?: string | null; sigs?: (string | null)[] | null }[];
const answers = cases.map(({ rules, events, sig, sigs }) => {
  let log = sig ? gate.request(rules, [], 'p0', 'act', 'r', when(0), null, sig) : gate.request(rules, [], 'p0', 'act', 'r', when(0));
  const id = head(log);
  const answers = events.map((e, i) => {
    const detail: Record<string, unknown> = { kind: kinds[e[0]], ref: id };
    if (e[0] === 'c') { detail.passed = e.endsWith('+'); detail.evidence = null; }
    if (sigs?.[i]) detail.sig = sigs[i];
    const [actor, end] = e.slice(1).replace(/[+-]$/, '').split('@');
    if (end !== undefined) detail.until = when(Number(end));
    try {
      const next = add(log, make('p' + actor, words[e[0]], 'r', when(i + 1), detail));
      if (!gate.audit(rules, next).ok) return 'n';
      log = next;
      return 'y:' + gate.status(rules, log, id);
    } catch {
      return 'n';
    }
  });
  // how it stands a second after the last event
  const q = gate.requests(rules, log, 0, when(events.length + 1))[0];
  const given = q.approvals.map((a, i) => { const end = q.until?.[i]; return a.slice(1) + (end ? `@${Number(end.slice(14, 16)) * 60 + Number(end.slice(17, 19))}` : ''); });
  return [...answers, `=${q.status}:${given.join(',')}`];
});
process.stdout.write(JSON.stringify(answers));
