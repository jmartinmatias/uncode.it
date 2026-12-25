/**
 * kept-machine: a kept machine that signs its events (specs/level-3/gate/SPEC.md, "Signed requests
 * (13 Dec 2026)").
 *
 * The cases of implementations/python/level-5/kept-machine/test_kept_machine_askers.py, in
 * TypeScript. kept-machine.test.ts runs them (the test runner starts one file for each brick).
 */
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Chain } from '../../level-1/chain/index';
import { publicKey, sign } from '../../level-1/signature/index';
import * as gate from '../../level-3/gate/index';
import type { Context, MachineConfig } from '../../level-3/state-machine/state-machine';
import * as keeper from '../../level-4/keeper/index';
import { keptMachine, KeptMachineError, type KeptMachine, type Rules } from './index';

const SA = '11'.repeat(32), SC = '33'.repeat(32); // test keys, used nowhere else
const BOT = 'agent:a';
const RULES: Rules = { steps: { approval: false, askers: { [BOT]: publicKey(SA) } } };
const PLAIN: Rules = { steps: { approval: false } };
const CONFIG: MachineConfig<Context> = { initial: 'planning', context: {}, states: { planning: { on: { PROPOSE: 'acting' } }, acting: { on: { NEXT: 'planning' } } } };

const fresh = (limit?: number): string => { const p = join(mkdtempSync(join(tmpdir(), 'kept-machine-askers-')), 'log.json'); keeper.init(p, limit); return p; };
const machine = (path: string, secret?: string | null, rules: Rules = RULES): KeptMachine => keptMachine(path, rules, BOT, 'run', CONFIG, 'steps', secret);
const why = (fn: () => unknown): string => {
  try { fn(); return 'accepted'; } catch (e) { return e instanceof KeptMachineError ? e.message : 'not a KeptMachineError: ' + (e as Error).message; }
};
type Detail = { kind?: string; sig?: unknown; data?: unknown };
const detailOf = (link: Chain[number]): Detail => (link.entry as { detail: Detail }).detail;
const asks = (log: Chain): Detail[] => log.map(detailOf).filter((d) => d.kind === 'request');
/** Whether every request of the file is signed by SA for the place it stands at. */
const signedInPlace = (log: Chain): boolean => log.every((link) => {
  const e = link.entry as { who: string; what: string; rule: string; when: string };
  return detailOf(link).kind !== 'request' || detailOf(link).sig === sign(gate.requestMessage(link.prev, e.who, e.what, e.rule, e.when, detailOf(link).data ?? null), SA);
});
const isOk = (r: { kind: string }): boolean => r.kind === 'ok';

export function askersCases(): { passed: number; failed: number } {
  let passed = 0, failed = 0;
  const test = (name: string, fn: () => boolean): void => {
    let ok = false, note = '';
    try { ok = fn(); } catch (e) { note = ' — ' + (e as Error).message; }
    console.log(`${ok ? '✅' : '❌'} ${name}${note}`);
    if (ok) passed++; else failed++;
  };

  test('askers: with its key each event is a signed request', () => {
    const p = fresh(), m = machine(p, SA);
    const moved = isOk(m.send('PROPOSE')) && isOk(m.send('NEXT')) && machine(p, SA).state() === 'planning';
    const log = keeper.load(p);
    return moved && asks(log).length === 2 && asks(log).every((a) => typeof a.sig === 'string' && !!a.sig) && asks(log)[0].sig !== asks(log)[1].sig
      && signedInPlace(log) && keeper.audit(p, RULES).ok;
  });

  test('askers: without a key or with another key the machine does not move', () => {
    const p = fresh();
    return [undefined, null, SC].every((secret) => why(() => machine(p, secret).send('PROPOSE')) === 'gate: bad signature')
      && keeper.load(p).length === 0 && machine(p, SA).state() === 'planning';
  });

  test('askers: a refused event writes nothing and needs no signature', () => {
    const p = fresh();
    return !isOk(machine(p).send('NEXT')) && keeper.load(p).length === 0;
  });

  test('askers: a secret that is not a key is refused when the machine is made', () =>
    why(() => machine(fresh(), 'not a key')) === 'kept-machine: that is not a signing key' && why(() => machine(fresh(), '')) === 'kept-machine: that is not a signing key');

  test('askers: it goes on signing in a new file', () => {
    const p = fresh(6), m = machine(p, SA);
    for (let n = 0; n < 6; n++) if (!isOk(m.send('PROPOSE')) || !isOk(m.send('NEXT'))) return false;
    const rolled = keeper.parts(p).length >= 3 && keeper.audit(p, RULES).ok && keeper.parts(p).every(signedInPlace) && machine(p, SA).state() === 'planning';
    // and in the newest file a step without the key is still refused, and writes nothing
    const size = keeper.load(p, true).length;
    return rolled && why(() => machine(p).send('PROPOSE')) === 'gate: bad signature' && keeper.load(p, true).length === size && m.events().length === 12;
  });

  test('askers: under a rule without askers a machine is as before, with a key or without', () => {
    const p = fresh(), q = fresh(), at = '2026-12-13T10:00:00Z';
    const moved = isOk(machine(p, undefined, PLAIN).send('PROPOSE', null, null, at)) && isOk(machine(q, SA, PLAIN).send('PROPOSE', null, null, at));
    return moved && !('sig' in asks(keeper.load(p))[0]) && typeof asks(keeper.load(q))[0].sig === 'string'
      && JSON.stringify(asks(keeper.load(p))[0].data) === JSON.stringify(asks(keeper.load(q))[0].data) && keeper.audit(p, PLAIN).ok && keeper.audit(q, PLAIN).ok;
  });

  // A rule names the log it is for (25 Dec 2026; specs/level-3/gate/SPEC.md).
  test('log: a machine does not take its state from a log of another name', () => {
    const named = (log: string): Rules => ({ steps: { ...RULES.steps, stamped: true, log } });
    const ours = named('runs-2026'), theirs = named('runs-2027'), p = fresh(), q = fresh(), m = machine(p, SA, ours);
    const moved = isOk(m.send('PROPOSE')) && m.state() === 'acting';
    const log = keeper.load(p);
    keeper.save(q, log);
    const said = [why(() => machine(q, SA, theirs).state()), why(() => machine(q, SA, theirs).send('NEXT'))];
    return moved && asks(log).every((a) => (a as { stamp?: unknown }).stamp === gate.ruleStamp(ours.steps)) && keeper.audit(p, ours).ok
      && said.every((message) => message === 'gate: the log does not check out')
      && keeper.load(q).length === log.length && keeper.audit(q, theirs).reason === 'rule does not match its stamp';
  });

  return { passed, failed };
}
