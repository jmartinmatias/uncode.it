/**
 * keeper: signed requests on a keeper log (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)").
 *
 * The cases of implementations/python/level-4/keeper/test_keeper_askers.py, in TypeScript, and the
 * same signed log written by the two languages. keeper.test.ts runs them (the test runner starts
 * one file for each brick). The TypeScript keeper has no command line, so the Python case of a
 * request signed with a key file has no twin here.
 */
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Chain, head } from '../../level-1/chain/index';
import { publicKey, sign } from '../../level-1/signature/index';
import { DecisionRecord, add } from '../../level-2/record/index';
import * as gate from '../../level-3/gate/index';
import { KeeperError, Rules, act, answer, audit, find, ingest, init, load, parts, request, save, signRequest, submit } from './index';

const PY_KEEPER = join(__dirname, '..', '..', '..', 'python', 'level-4', 'keeper', '__init__.py');
const SA = '11'.repeat(32), SB = '22'.repeat(32), SC = '33'.repeat(32); // test keys, used nowhere else
const PA = publicKey(SA), PB = publicKey(SB);
const BOT = 'agent:a', ANA = 'person:ana', BO = 'person:bo';
const RULES: Rules = { money: { approval: true, approvers: [ANA, BO], keys: { [ANA]: PB, [BO]: PA }, askers: { [BOT]: PA } }, free: { approval: false } };
const T = [...Array(10).keys()].map((i) => `2026-12-13T10:00:0${i}Z`);

const dir = (): string => mkdtempSync(join(tmpdir(), 'keeper-askers-'));
const fresh = (limit?: number): string => { const p = join(dir(), 'log.json'); init(p, limit); return p; };
const why = (fn: () => unknown): string => { try { fn(); return 'accepted'; } catch (e) { return e instanceof KeeperError ? e.message : 'not a KeeperError: ' + (e as Error).message; } };
const detail = (log: Chain, at: number): Record<string, unknown> => (log[at].entry as { detail: Record<string, unknown> }).detail;
const bytes = (file: string): string => readFileSync(file).toString('latin1');

// The Python keeper, as a program of its own: it does the steps it is given on one log and says
// what each gave. A step is [what, ...]: ask (data, when, secret), approve (place of the id, who,
// secret, when), audit.
const PY_STEPS = `
import importlib.util, json, sys
s = importlib.util.spec_from_file_location("k", sys.argv[1]); k = importlib.util.module_from_spec(s); s.loader.exec_module(k)
log, rules, steps, ids = sys.argv[2], json.loads(sys.argv[3]), json.loads(sys.argv[4]), json.loads(sys.argv[5])
out = []
for step in steps:
    try:
        if step[0] == "init":
            k.init(log, **({"limit": step[1]} if step[1] else {})); out.append("made")
        elif step[0] == "ask":
            ids.append(k.request(log, rules, "agent:a", "pay", "money", step[1], at=step[2], secret=step[3])); out.append("asked")
        elif step[0] == "approve":
            out.append(k.answer(log, rules, "approve", ids[step[1]], step[2], secret=step[3], at=step[4])["status"])
        elif step[0] == "audit":
            out.append(k.audit(log, rules))
    except k.KeeperError as e:
        out.append(str(e))
print(json.dumps({"ids": ids, "out": out}))
`;
type Step = (string | number | null | Record<string, unknown>)[];
function python(log: string, steps: Step[], ids: string[] = []): { ids: string[]; out: unknown[] } {
  const run = spawnSync('python3', ['-B', '-c', PY_STEPS, PY_KEEPER, log, JSON.stringify(RULES), JSON.stringify(steps), JSON.stringify(ids)], { encoding: 'utf8' });
  if (run.status !== 0) throw new Error('the Python keeper stopped: ' + run.stderr.slice(-400));
  return JSON.parse(run.stdout);
}
const HAS_PYTHON = spawnSync('python3', ['-c', '']).status === 0;

export function askersCases(): { passed: number; failed: number } {
  let passed = 0, failed = 0;
  const test = (name: string, fn: () => boolean): void => {
    let ok = false, note = '';
    try { ok = fn(); } catch (e) { note = ' — ' + (e as Error).message; }
    console.log(`${ok ? '✅' : '❌'} ${name}${note}`);
    if (ok) passed++; else failed++;
  };

  test('askers: a request with the asker\'s key is signed and taken', () => {
    const p = fresh();
    const id = request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, SA);
    return find(p, RULES, id).status === 'waiting' && audit(p, RULES).ok && typeof detail(load(p), 0).sig === 'string' && !!detail(load(p), 0).sig;
  });

  test('askers: without a key, with another key or with no key at all it is refused, and nothing is written', () => {
    const p = fresh();
    return why(() => request(p, RULES, BOT, 'pay', 'money', { n: 1 })) === 'gate: bad signature'
      && why(() => request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, null)) === 'gate: bad signature'
      && why(() => request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, SC)) === 'gate: bad signature'
      && why(() => request(p, RULES, 'agent:x', 'pay', 'money', { n: 1 }, undefined, SA)) === 'gate: no key for asker'
      && why(() => request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, 'not a key')) === 'keeper: that is not a signing key'
      && load(p).length === 0;
  });

  test('askers: signRequest signs for the head of the log it is given, and gives nothing without a key', () => {
    const p = fresh();
    request(p, RULES, 'agent:z', 'look', 'free', null, T[0]);
    const log = load(p);
    return signRequest(log, BOT, 'pay', 'money', T[1], { n: 1 }, SA) === sign(gate.requestMessage(head(log), BOT, 'pay', 'money', T[1], { n: 1 }), SA)
      && signRequest(log, BOT, 'pay', 'money', T[1], { n: 1 }) === undefined && signRequest(log, BOT, 'pay', 'money', T[1], { n: 1 }, null) === undefined
      && signRequest(log, BOT, 'pay', 'money', T[1], null, SA) === signRequest(log, BOT, 'pay', 'money', T[1], undefined, SA)
      && why(() => signRequest(log, BOT, 'pay', 'money', T[1], { n: 1 }, 'not a key')) === 'keeper: that is not a signing key';
  });

  // A stamped rule on a keeper log (gate SPEC, "A request names its rule (24 Dec 2026)"), as the
  // Python keeper has it in test_keeper_stamp.py: each request carries the stamp of its rule, signed
  // or not, taken from a slip or not, and in the next file too; a log is refused under a changed rule.
  test('askers: requests under a stamped rule carry its stamp', () => {
    const money = { approval: true, approvers: [ANA], keys: { [ANA]: PB }, askers: { [BOT]: PA }, stamped: true };
    const rest = { notes: { approval: false, stamped: true }, free: { approval: false } };
    const rules: Rules = { money, ...rest }, other: Rules = { money: { ...money, approvers: [ANA, BO], keys: { [ANA]: PB, [BO]: PA } }, ...rest };
    const p = fresh(6), inbox = join(dir(), 'inbox');
    const id = request(p, rules, BOT, 'pay', 'money', { n: 1 }, undefined, SA);
    request(p, rules, BOT, 'look', 'free');
    submit(inbox, BOT, 'note', 'notes', { n: 1 });
    const taken = ingest(p, rules, inbox).taken.length === 1;
    const carried = [0, 1, 2].map((at) => detail(load(p), at).stamp).join() === [gate.ruleStamp(rules.money), '', gate.ruleStamp(rules.notes)].join();
    for (let n = 2; n < 6; n++) request(p, rules, BOT, 'pay', 'money', { n }, undefined, SA); // the log goes on in new files
    const rolled = parts(p).length > 1 && audit(p, rules).ok, before = bytes(p);
    const refused = why(() => answer(p, other, 'approve', id, BO, SA)) !== 'accepted' && !audit(p, other).ok && bytes(p) === before;
    return taken && carried && rolled && refused && answer(p, rules, 'approve', id, ANA, SB).status === 'allowed' && audit(p, rules).ok;
  });

  test('askers: each request is signed for the head it is added to', () => {
    const p = fresh();
    request(p, RULES, 'agent:z', 'look', 'free');
    const a = request(p, RULES, BOT, 'pay', 'money', { n: 1 }, T[1], SA);
    const b = request(p, RULES, BOT, 'pay', 'money', { n: 1 }, T[1], SA); // the same thing asked again, at the same time: a new signature
    const log = load(p);
    return a !== b && detail(log, 1).sig !== detail(log, 2).sig && audit(p, RULES).ok;
  });

  test('askers: the holder of the asker\'s key cannot approve or deny under another name', () => {
    const p = fresh();
    const id = request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, SA);
    const refused = why(() => answer(p, RULES, 'approve', id, BO, SA)) === 'gate: self approval' && why(() => answer(p, RULES, 'deny', id, BO, SA)) === 'gate: self approval';
    const allowed = answer(p, RULES, 'approve', id, ANA, SB).status === 'allowed';
    act(p, RULES, id, () => 'paid');
    return refused && allowed && find(p, RULES, id).status === 'done' && audit(p, RULES).ok && load(p).length === 4;
  });

  test('askers: a signed request copied into the file fails the audit at the copy', () => {
    const p = fresh();
    request(p, RULES, BOT, 'pay', 'money', { n: 1 }, undefined, SA);
    const log = load(p);
    save(p, add(log, log[0].entry as DecisionRecord));
    const verdict = audit(p, RULES);
    return !verdict.ok && verdict.at === 1 && verdict.reason.startsWith('bad signature');
  });

  test('askers: a slip under a rule with askers is refused, and nothing is written', () => {
    const p = fresh(), inbox = join(dir(), 'inbox');
    submit(inbox, BOT, 'pay', 'money', { n: 1 });
    const report = ingest(p, RULES, inbox);
    return report.taken.length === 0 && report.refused.map((r) => r.reason).join() === 'gate: bad signature' && load(p).length === 0;
  });

  test('askers: a rule without askers is as before, with a key or without', () => {
    const p = fresh(), q = fresh();
    const plain = request(p, RULES, 'agent:z', 'look', 'free', { n: 1 }, T[0]);
    const signed = request(q, RULES, 'agent:z', 'look', 'free', { n: 1 }, T[0], SA); // the signature is kept and not read
    return JSON.stringify(detail(load(p), 0)) === '{"kind":"request","data":{"n":1}}' && find(p, RULES, plain).status === 'allowed'
      && typeof detail(load(q), 0).sig === 'string' && find(q, RULES, signed).status === 'allowed' && audit(p, RULES).ok && audit(q, RULES).ok;
  });

  test('askers: signed requests live through a new file, and the asker\'s key still decides nothing there', () => {
    const p = fresh(4);
    const first = request(p, RULES, BOT, 'pay', 'money', { n: 0 }, undefined, SA);
    for (let n = 1; n < 7; n++) {
      const id = request(p, RULES, BOT, 'pay', 'money', { n }, undefined, SA);
      answer(p, RULES, 'approve', id, ANA, SB);
      act(p, RULES, id, () => 'paid');
      if (find(p, RULES, id).status !== 'done') return false;
    }
    const rolled = parts(p).length >= 3 && audit(p, RULES).ok;
    // the first request is still open, carried into the newest file
    const refused = why(() => answer(p, RULES, 'approve', first, BO, SA)) === 'gate: self approval';
    return rolled && refused && answer(p, RULES, 'approve', first, ANA, SB).status === 'allowed' && audit(p, RULES).ok;
  });

  test('askers: a signed request copied into a file after a roll-over fails the audit', () => {
    const p = fresh(4);
    for (let n = 0; n < 6; n++) request(p, RULES, BOT, 'pay', 'money', { n }, undefined, SA);
    const log = load(p, true);
    const at = log.findIndex((link) => (link.entry as { detail?: { kind?: string } }).detail?.kind === 'request');
    if (parts(p).length < 2 || at < 1 || !audit(p, RULES).ok) return false;
    save(p, add(log, log[at].entry as DecisionRecord));
    const verdict = audit(p, RULES);
    return !verdict.ok && verdict.at === log.length && verdict.reason.startsWith('bad signature');
  });

  // A rule names the log it is for (25 Dec 2026; specs/level-3/gate/SPEC.md).
  test('log: the start of one log saved over a new log of another name is refused, and its effect runs once, not twice', () => {
    const named = (log: string): Rules => ({ ...RULES, money: { ...RULES.money, stamped: true, log } });
    const ours = named('payments-2026'), theirs = named('payments-2027'), a = fresh(), b = fresh(), ran: string[] = [];
    const id = request(a, ours, BOT, 'pay', 'money', { n: 1 }, undefined, SA);
    answer(a, ours, 'approve', id, ANA, SB);
    save(b, load(a)); // the request and its approval, copied before the first log acts on them
    const paid = act(a, ours, id, () => { ran.push('a'); return 'paid'; }).ok;
    const verdict = audit(b, theirs), held = bytes(b);
    const refused = why(() => act(b, theirs, id, () => { ran.push('b'); return 'paid'; }));
    const again = why(() => request(b, theirs, BOT, 'pay', 'money', { n: 2 }, undefined, SA));
    return paid && audit(a, ours).ok && detail(load(a), 0).stamp === gate.ruleStamp(ours.money)
      && !verdict.ok && verdict.at === 0 && verdict.reason === 'rule does not match its stamp'
      && refused === 'gate: the log does not check out' && again === refused && ran.join() === 'a' && bytes(b) === held;
  });

  // ---- the same signed log in Python and in TypeScript ----
  if (!HAS_PYTHON) console.log('   (the cases with the Python keeper are skipped: no python3 here)');
  else {
    test('cross: a signed request is the same bytes in the file whichever language wrote it', () => {
      const mine = fresh(), theirs = join(dir(), 'log.json');
      request(mine, RULES, BOT, 'pay', 'money', { n: 1 }, T[0], SA);
      request(mine, RULES, BOT, 'pay', 'money', { n: 2 }, T[1], SA);
      const py = python(theirs, [['init', null], ['ask', { n: 1 }, T[0], SA], ['ask', { n: 2 }, T[1], SA]]);
      return py.out.join() === 'made,asked,asked' && bytes(mine) === bytes(theirs) && py.ids[1] === head(load(mine));
    });
    test('cross: a signed log written by Python audits clean here, is gone on with here, and audits clean there', () => {
      const log = join(dir(), 'log.json');
      const py = python(log, [['init', null], ['ask', { n: 1 }, T[0], SA], ['approve', 0, BO, SA, T[1]], ['approve', 0, ANA, SB, T[1]], ['ask', { n: 2 }, T[2], null], ['audit']]);
      const theirs = JSON.stringify(py.out) === JSON.stringify(['made', 'asked', 'gate: self approval', 'allowed', 'gate: bad signature', { ok: true, at: -1, reason: '' }]);
      const read = audit(log, RULES).ok && find(log, RULES, py.ids[0]).status === 'allowed';
      const id = request(log, RULES, BOT, 'pay', 'money', { n: 3 }, T[3], SA);
      const refused = why(() => answer(log, RULES, 'approve', id, BO, SA, T[4])) === 'gate: self approval';
      const then = python(log, [['audit'], ['approve', 1, BO, SA, T[4]], ['approve', 1, ANA, SB, T[4]], ['audit']], [py.ids[0], id]);
      return theirs && read && refused && audit(log, RULES).ok
        && JSON.stringify(then.out) === JSON.stringify([{ ok: true, at: -1, reason: '' }, 'gate: self approval', 'allowed', { ok: true, at: -1, reason: '' }]);
    });
    test('cross: a signed log that rolled over in one language is gone on with and audited in the other', () => {
      const log = join(dir(), 'log.json');
      const steps: Step[] = [['init', 3]];
      for (let n = 0; n < 5; n++) steps.push(['ask', { n }, T[n], SA]);
      const py = python(log, [...steps, ['audit']]);
      const rolled = parts(log).length >= 2 && audit(log, RULES).ok && (py.out[py.out.length - 1] as { ok: boolean }).ok;
      const refused = why(() => answer(log, RULES, 'approve', py.ids[0], BO, SA, T[6])) === 'gate: self approval';
      const ids = [...py.ids];
      for (let n = 5; n < 9; n++) ids.push(request(log, RULES, BOT, 'pay', 'money', { n }, T[7], SA));
      const then = python(log, [['audit'], ['approve', 0, BO, SA, T[8]], ['approve', 7, BO, SA, T[8]], ['approve', 7, ANA, SB, T[8]], ['ask', { n: 9 }, T[9], SA], ['audit']], ids);
      return rolled && refused && parts(log).length >= 3 && audit(log, RULES).ok
        && JSON.stringify(then.out) === JSON.stringify([{ ok: true, at: -1, reason: '' }, 'gate: self approval', 'gate: self approval', 'allowed', 'asked', { ok: true, at: -1, reason: '' }]);
    });
  }
  return { passed, failed };
}
