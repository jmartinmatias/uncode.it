/**
 * kept-machine — tests, and the rules proved in Lean (proofs/lean/Uncode/Level5.lean, kept-machine).
 */
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { head } from '../../level-1/chain/index';
import type { Context, MachineConfig } from '../../level-3/state-machine/state-machine';
import * as keeper from '../../level-4/keeper/index';
import { keptMachine, KeptMachineError, Rules } from './index';
import { rolloverCases } from './rollover.cases';
import { askersCases } from './askers.cases';

let passed = 0;
let failed = 0;
function test(name: string, fn: () => boolean) {
  try {
    if (fn()) { console.log(`✅ ${name}`); passed++; } else { console.log(`❌ ${name}`); failed++; }
  } catch (e) {
    console.log(`❌ ${name} — ${(e as Error).message}`);
    failed++;
  }
}
const why = (fn: () => unknown): string => {
  try { fn(); return 'accepted'; } catch (e) { return e instanceof KeptMachineError ? e.message : 'not a KeptMachineError: ' + (e as Error).message; }
};
const RULES: Rules = { free: { approval: false }, money: { approval: true, approvers: ['person:ana'] } } as unknown as Rules;
type C = Context & { step: number; fails: number; last?: unknown };
const CONFIG: MachineConfig<C> = {
  initial: 'planning',
  context: { step: 0, fails: 0 },
  states: {
    planning: { on: { PROPOSE: 'acting', FINISH: 'done' } },
    acting: { on: {
      OK: { target: 'acting', action: (c) => { c.fails = 0; } },
      FAIL: { target: 'acting', guard: (c) => c.fails < 2, action: (c) => { c.fails += 1; } },
      NEXT: { target: 'planning', action: (c, p) => { c.step += 1; c.last = p; } },
    } },
    done: {},
  },
};
const T = [...Array(10).keys()].map((i) => `2026-11-25T10:00:0${i}Z`);
const fresh = (): string => { const p = join(mkdtempSync(join(tmpdir(), 'kept-')), 'log.json'); keeper.init(p); return p; };
const machine = (p: string, who = 'agent:a', name = 'run') => keptMachine<C>(p, RULES, who, name, CONFIG, 'free');
const isOk = (r: { kind: string }): boolean => r.kind === 'ok';

// kept_last_record_is_where_the_machine_is
test('rule: a new process finds the machine where it was', () => {
  const p = fresh(); const m = machine(p);
  const start = m.state() === 'planning' && JSON.stringify(m.context()) === '{"step":0,"fails":0}';
  const sent = isOk(m.send('PROPOSE')) && isOk(m.send('FAIL')) && isOk(m.send('NEXT', { note: 'x' }));
  const again = machine(p); // nothing is carried over but the log
  return start && sent && again.state() === 'planning' && JSON.stringify(again.context()) === '{"step":1,"fails":1,"last":{"note":"x"}}' &&
    isOk(again.send('PROPOSE')) && machine(p).state() === 'acting';
});

// a tool bound to a stage of the workflow
import { toolbox } from '../toolbox/index';
test('a tool bound to a stage with onlyIn runs only there, and a restart keeps the binding', () => {
  const p = fresh(); const ran: unknown[] = [];
  const both = () => { const m = machine(p); return { m, box: toolbox(p, RULES, 'agent:a', { act: { fn: (a) => { ran.push(a); return 'ok'; }, rule: 'free', onlyIf: m.onlyIn('acting') } }) }; };
  let { m, box } = both();
  const reason = m.onlyIn('acting')();
  const id = box.ask('act', 1, 'a1'); // asking is not bound to the stage; running is
  const nothing = ran.length === 0 && box.story('a1').status === 'allowed'; // the toolbox tests show the run refused
  m.send('PROPOSE');
  ({ m, box } = both());
  return reason === "'run' is in 'planning', not in 'acting'" && nothing &&
    m.onlyIn('acting')() === null && m.onlyIn('planning', 'done')() === "'run' is in 'acting', not in 'planning' or 'done'" && !!id;
});

// a tool's outcome moves the workflow (kept_key_twice_is_once put to use)
test('sendOutcome sends the matching event once, also after a restart', () => {
  const p = fresh(); const m = machine(p);
  const on = { done: 'PROPOSE', failed: 'FINISH' };
  const story = { id: 'abc123', status: 'done' };
  const nothingYet = m.sendOutcome({ id: 'abc123', status: 'started' }, on) === null && m.events().length === 0;
  const first = m.sendOutcome(story, on);
  const size = keeper.load(p).length;
  const again = m.sendOutcome(story, on); const restarted = machine(p).sendOutcome(story, on);
  const refused = m.sendOutcome({ id: 'other', status: 'done' }, on); // PROPOSE is not accepted in 'acting'
  let bad = '';
  try { m.sendOutcome({ status: 'done' } as unknown as { id: string; status: string }, on); } catch (e) { bad = (e as Error).message; }
  return nothingYet && first !== null && isOk(first) && again !== null && isOk(again) && restarted !== null && isOk(restarted) &&
    keeper.load(p).length === size && m.events().map((e) => e.event).join() === 'PROPOSE' && m.events()[0].key === 'outcome:abc123:done' &&
    refused !== null && !isOk(refused) && bad.includes('an id and a status');
});

// kept_stopped_and_resumed_is_the_same_log
test('rule: stopping anywhere gives the same log as not stopping', () => {
  const events: [string, unknown][] = [['PROPOSE', null], ['FAIL', null], ['nope', null], ['FAIL', null], ['FAIL', null], ['OK', null], ['NEXT', 7], ['FINISH', null]];
  const heads = [[], [3], [1, 2, 5], [0, 1, 2, 3, 4, 5, 6, 7]].map((stops: number[]) => {
    const p = fresh(); let m = machine(p);
    events.forEach(([event, payload], i) => { if (stops.includes(i)) m = machine(p); m.send(event, payload, null, T[i]); });
    return machine(p).state() + ' ' + head(keeper.load(p));
  });
  return heads.every((h) => h === heads[0]) && heads[0].startsWith('done ');
});

// kept_refused_event_records_nothing, kept_at_most_one_record_per_event
test('rule: a refused event writes nothing', () => {
  const p = fresh(); const m = machine(p);
  const before = keeper.load(p).length;
  const refused = ['NEXT', 'nope', 'OK'].every((e) => !isOk(m.send(e)) && keeper.load(p).length === before);
  m.send('PROPOSE'); m.send('FAIL'); m.send('FAIL');
  const size = keeper.load(p).length;
  const third = m.send('FAIL'); // the guard says no the third time
  const events = m.events();
  return refused && !isOk(third) && keeper.load(p).length === size && events.map((e) => e.event).join() === 'PROPOSE,FAIL,FAIL' &&
    events.map((e) => e.n).join() === '0,1,2' && events[2].state === 'acting' && (events[2].context as C).fails === 2;
});

// kept_key_twice_is_once
test('rule: an event sent again with its key is not sent twice', () => {
  const p = fresh(); const m = machine(p);
  m.send('PROPOSE');
  const first = m.send('FAIL', null, 'call-7');
  const size = keeper.load(p).length;
  const again = machine(p).send('FAIL', null, 'call-7'); // after a restart, the same outcome is reported again
  return isOk(first) && isOk(again) && keeper.load(p).length === size && m.context().fails === 1 &&
    why(() => m.send('OK', null, 'call-7')).includes('different event');
});

test('can agrees with send; two machines in one log do not mix; nothing is left pending', () => {
  const p = fresh(); const a = machine(p, 'agent:a', 'run-a'); const b = machine(p, 'agent:a', 'run-b');
  const can = a.can('PROPOSE') && !a.can('NEXT');
  a.send('PROPOSE');
  return can && a.state() === 'acting' && b.state() === 'planning' && machine(p, 'agent:b', 'run-a').state() === 'planning' &&
    keeper.audit(p, RULES).ok && keeper.pending(p, RULES).length === 0;
});

test('what a kept machine refuses', () => {
  const p = fresh(); const m = machine(p);
  const reasons = [
    why(() => keptMachine(p, RULES, 'agent:a', 'm', CONFIG, 'nope')),
    why(() => keptMachine(p, RULES, 'agent:a', 'm', CONFIG, 'money')),
    why(() => keptMachine(p, RULES, 'agent:a', 'm', { ...CONFIG, initial: 'no-such-state' }, 'free')),
    why(() => keptMachine(p, RULES, 'agent:a', '', CONFIG, 'free')),
    why(() => m.send('PROPOSE', () => 1)),
    why(() => m.send('PROPOSE', null, '')),
    why(() => machine(join(tmpdir(), 'no-such-kept-log.json')).state()),
  ];
  m.send('PROPOSE');
  reasons.push(why(() => keptMachine(p, RULES, 'agent:a', 'run', { initial: 'planning', states: { planning: {} } }, 'free').state()));
  const words = ['rules do not have', 'waits for a person', 'not defined', 'name', 'plain data', 'key', 'cannot read a log', 'does not have'];
  return reasons.every((r, i) => r.includes(words[i]));
});

test('undefined in a payload or in the context: the step is recorded and the machine goes on', () => { // 24 Dec 2026
  const p = fresh(); const m = machine(p);
  // NEXT keeps its payload in the context, and with no payload that is undefined
  const sent = isOk(m.send('PROPOSE', { note: undefined }, 'k')) && isOk(m.send('NEXT')) && isOk(m.send('PROPOSE', { note: undefined }, 'k')) && isOk(m.send('PROPOSE'));
  return sent && machine(p).state() === 'acting' && machine(p).events().length === 3 && keeper.audit(p, RULES).ok;
});

// The log is the same in every language: the same events at the same times give the same head.
test('shared head: the same events give the same log as in Python', () => {
  const p = fresh(); const m = machine(p);
  const sent = isOk(m.send('PROPOSE', null, null, T[0])) && isOk(m.send('FAIL', null, 'c1', T[1])) && isOk(m.send('FAIL', null, 'c1', T[2])) &&
    isOk(m.send('NEXT', { note: 'x' }, null, T[3])) && !isOk(m.send('nope', null, null, T[4]));
  const fixture = join(__dirname, '..', '..', '..', '..', 'specs', 'level-5', 'kept-machine', 'fixture-head.txt');
  return sent && head(keeper.load(p)) === readFileSync(fixture, 'utf8').trim();
});

// A log in several files (7 Dec 2026): the cases of rollover.cases.ts, run here because the
// runner takes the first test file of a brick only.
// "Failed" until the last step has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1;
rolloverCases().then((more) => {
  passed += more.passed; failed += more.failed;
  // Signed requests (13 Dec 2026): the cases of askers.cases.ts, run here for the same reason.
  const signed = askersCases();
  passed += signed.passed; failed += signed.failed;
  console.log(`\n${passed}/${passed + failed} tests passed`);
  process.exit(failed > 0 ? 1 : 0);
}, (e) => { console.log('the cases of a log in several files stopped: ' + (e as Error).message); process.exit(1); });
