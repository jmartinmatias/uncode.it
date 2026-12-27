/**
 * toolbox — tests, and the rules proved in Lean (proofs/lean/Uncode/Level5.lean, toolbox).
 */
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { head } from '../../level-1/chain/index';
import { start as gateStart } from '../../level-3/gate/index';
import * as keeper from '../../level-4/keeper/index';
import { toolbox, history, timeline, ToolboxError, Rules, Tool, LEFT_STARTED } from './index';
import { rolloverCases } from './rollover.cases';
import { askersCases } from './askers.cases';

let passed = 0;
let failed = 0;
async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    if (await fn()) { console.log(`✅ ${name}`); passed++; } else { console.log(`❌ ${name}`); failed++; }
  } catch (e) {
    console.log(`❌ ${name} — ${(e as Error).message}`);
    failed++;
  }
}
const why = async (fn: () => unknown): Promise<string> => {
  try { await fn(); return 'accepted'; } catch (e) { return e instanceof ToolboxError ? e.message : 'not a ToolboxError: ' + (e as Error).message; }
};
const FIXTURE = join(__dirname, '..', '..', '..', '..', 'specs', 'level-5', 'toolbox');
// RFC 8032 test key 1: a published test key, not a secret.
const SK = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60';
const RULES: Rules = JSON.parse(readFileSync(join(FIXTURE, 'fixture-rules.json'), 'utf8'));
const T = [...Array(10).keys()].map((i) => `2026-11-25T10:00:0${i}Z`);
const fresh = (): string => { const p = join(mkdtempSync(join(tmpdir(), 'toolbox-')), 'log.json'); keeper.init(p); return p; };
const delay = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
const boxWith = (path: string, ran: unknown[], who = 'agent:a', failTimes = 0, extra: Partial<Tool> = {}) => {
  const note = (args: unknown): unknown => {
    ran.push(args);
    if (ran.filter((a) => JSON.stringify(a) === JSON.stringify(args)).length <= failTimes) throw new Error('not yet');
    return { did: args };
  };
  return toolbox(path, RULES, who, { note: { fn: note, rule: 'free', ...extra }, pay: { fn: note, rule: 'money' } });
};

async function run() {
  // ---- a yes that ends, and a no that takes a yes back (27 Dec 2026) ----
  await test('a call whose approval ran out waits again and runs nothing', async () => {
    const p = fresh(), ran: unknown[] = [], box = boxWith(p, ran), call = async (at: string): Promise<string> => (await box.call('pay', { to: 'bob' }, 'p1', at)).status;
    const { id } = await box.call('pay', { to: 'bob' }, 'p1', T[0]);
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK, T[1], T[2]);
    const late = await call(T[3]) === 'waiting' && (await box.runAllowed(2, T[3])).length === 0 && box.history().map((s) => s.status).join() === 'waiting'
      && (await why(() => box.run(id, T[3]))).includes('not allowed') && ran.length === 0;
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK, T[4], T[5]);
    return late && await call(T[5]) === 'done' && await call(T[6]) === 'done' && ran.length === 1;
  });
  await test('a no after the yes stops the call', async () => {
    const p = fresh(), ran: unknown[] = [], box = boxWith(p, ran), { id } = await box.call('pay', { to: 'bob' }, 'p1');
    for (const kind of ['approve', 'deny'] as const) keeper.answer(p, RULES, kind, id, 'person:ana', SK);
    return (await box.call('pay', { to: 'bob' }, 'p1')).status === 'denied' && (await box.runAllowed()).length === 0 && ran.length === 0;
  });

  // toolbox_ask_twice_is_once, toolbox_ask_files_the_key, toolbox_keys_are_never_asked_twice
  await test('rule: asking twice with one key is one request', () => {
    const p = fresh(); const box = boxWith(p, []);
    const first = box.ask('note', { n: 1 }, 'a');
    const size = keeper.load(p).length;
    const again = box.ask('note', { n: 1 }, 'a');
    const other = box.ask('note', { n: 2 }, 'b');
    return again === first && keeper.load(p).length === size + 1 && other !== first &&
      box.history().map((s) => s.key).join() === 'a,b' && box.ask('note', { n: 1 }) !== box.ask('note', { n: 1 });
  });

  await test('a key used for a different call is refused; two askers may share a key', async () => {
    const p = fresh(); const a = boxWith(p, []); const b = boxWith(p, [], 'agent:b');
    a.ask('note', { n: 1 }, 'k');
    const other = await why(() => a.ask('note', { n: 2 }, 'k'));
    const otherTool = await why(() => a.ask('pay', { n: 1 }, 'k'));
    return other.includes('different call') && otherTool.includes('different call') && b.ask('note', { n: 1 }, 'k') !== a.ask('note', { n: 1 }, 'k') &&
      a.history().length === 1 && b.history().length === 1;
  });

  // toolbox_call_repeated_stays_within_the_tries
  await test('rule: a call repeated runs the tool once', async () => {
    const p = fresh(); const ran: unknown[] = []; const box = boxWith(p, ran);
    const first = await box.call('note', { n: 1 }, 'a');
    const again = [await box.call('note', { n: 1 }, 'a'), await box.call('note', { n: 1 }, 'a')];
    return first.status === 'done' && JSON.stringify(first.result) === '{"did":{"n":1}}' && ran.length === 1 &&
      again.every((s) => JSON.stringify(s) === JSON.stringify(first));
  });

  // toolbox_not_allowed_never_runs
  await test('rule: a tool that is not allowed never runs', async () => {
    const p = fresh(); const ran: unknown[] = []; const box = boxWith(p, ran);
    const waiting = await box.call('pay', { to: 'bob' }, 'p1');
    const stillWaiting = await box.call('pay', { to: 'bob' }, 'p1');
    const direct = await why(() => box.run(waiting.id));
    keeper.answer(p, RULES, 'deny', waiting.id, 'person:ana', SK);
    const denied = await box.call('pay', { to: 'bob' }, 'p1');
    return waiting.status === 'waiting' && stillWaiting.status === 'waiting' && direct.includes('not allowed') &&
      denied.status === 'denied' && denied.denied_by === 'person:ana' && ran.length === 0;
  });

  await test('an approved call runs on the next call', async () => {
    const p = fresh(); const ran: unknown[] = []; const box = boxWith(p, ran);
    const id = (await box.call('pay', { to: 'bob' }, 'p1')).id;
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK);
    const done = await box.call('pay', { to: 'bob' }, 'p1');
    return done.status === 'done' && done.approved_by.join() === 'person:ana' && ran.length === 1;
  });

  await test("the tool's tries come from the keeper", async () => {
    const p = fresh(); const ran: unknown[] = [];
    const story = await boxWith(p, ran, 'agent:a', 2, { attempts: 3 }).call('note', 'flaky', 'f');
    const ran2: unknown[] = [];
    const box2 = boxWith(p, ran2, 'agent:b', 9, { attempts: 2 });
    const broken = await box2.call('note', 'broken', 'g');
    const again = await box2.call('note', 'broken', 'g');
    return story.status === 'done' && ran.length === 3 && broken.status === 'failed' && broken.reason === 'not yet (after 2 attempts)' &&
      ran2.length === 2 && JSON.stringify(again) === JSON.stringify(broken);
  });

  await test('a tool that returns a promise is waited for', async () => {
    const p = fresh();
    const box = toolbox(p, RULES, 'agent:a', { slow: { fn: async (a) => { await delay(10); return { did: a }; }, rule: 'free' } });
    const story = await box.call('slow', 5, 's');
    return story.status === 'done' && JSON.stringify(story.result) === '{"did":5}';
  });

  // toolbox_only_a_death_leaves_it_started. A process that died is a request left started: "start" is written by hand.
  await test('rule: a call left started is reported and not run again', async () => {
    const p = fresh(); const ran: unknown[] = []; const box = boxWith(p, ran);
    const id = box.ask('note', 7, 'p');
    keeper.update(p, (log) => gateStart(RULES, log, id, keeper.now(log)));
    const story = await box.call('note', 7, 'p');
    const stuck = box.stuck();
    keeper.resolve(p, RULES, id, 'person:ana', { done: 'it was written' });
    const resolved = await box.call('note', 7, 'p');
    return story.status === 'started' && ran.length === 0 && stuck.length === 1 && stuck[0].id === id &&
      resolved.status === 'done' && resolved.resolved_by === 'person:ana' && box.stuck().length === 0;
  });

  // toolbox_never_more_than_the_limit_at_once
  await test('rule: runAllowed runs everything allowed, never more than the limit at once', async () => {
    const p = fresh(); let now = 0, peak = 0;
    const slow = async (a: unknown) => { now++; peak = Math.max(peak, now); await delay(30); now--; return a; };
    const box = toolbox(p, RULES, 'agent:a', { slow: { fn: slow, rule: 'free' }, pay: { fn: slow, rule: 'money' } });
    const ids = [0, 1, 2, 3, 4].map((n) => box.ask('slow', n, `s${n}`));
    const waiting = box.ask('pay', 1, 'p');
    const stories = await box.runAllowed(2);
    const nothingLeft = await box.runAllowed(2);
    return stories.map((s) => s.id).join() === ids.join() && stories.every((s) => s.status === 'done') && peak === 2 &&
      keeper.find(p, RULES, waiting).status === 'waiting' && nothingLeft.length === 0;
  });

  await test('history tells the whole story, to a reader without the tools too', async () => {
    const p = fresh();
    await boxWith(p, [], 'agent:a', 9).call('note', 'x', 'fails');
    const b = boxWith(p, [], 'agent:b');
    await b.call('pay', 2, 'y');
    keeper.request(p, RULES, 'agent:a', 'something else', 'free', { not: 'a tool call' });
    const everyone = history(p, RULES);
    const fields = 'approved_by,args,asked_at,denied_by,ended_at,id,key,reason,resolved_by,result,rule,started_at,status,tool,who'; // rule added 25 Nov 2026, at the owner's word
    return everyone.map((c) => `${c.who} ${c.tool} ${c.status}`).join('; ') === 'agent:a note failed; agent:b pay waiting' &&
      everyone[0].reason === 'not yet' && Object.keys(everyone[0]).sort().join() === fields &&
      JSON.stringify(history(p, RULES, 'agent:b')) === JSON.stringify([everyone[1]]) && JSON.stringify(b.history()) === JSON.stringify([everyone[1]]) &&
      keeper.audit(p, RULES).ok;
  });

  await test('what a toolbox refuses', async () => {
    const p = fresh(); const box = boxWith(p, []);
    const foreign = keeper.request(p, RULES, 'agent:a', 'something else', 'free', null);
    const reasons = [
      await why(() => toolbox(p, RULES, 'agent:a', { x: { rule: 'free' } as unknown as Tool })),
      await why(() => toolbox(p, RULES, 'agent:a', { x: { fn: () => 1, rule: 'nope' } })),
      await why(() => toolbox(p, RULES, '', {})),
      await why(() => box.ask('fly')),
      await why(() => box.ask('note', 1, '')),
      await why(() => boxWith(join(tmpdir(), 'no-such-toolbox-log.json'), []).ask('note', 1)),
      await why(() => box.ask('note', () => 1)),
      await why(() => box.run(foreign)),
    ];
    const words = ['needs a function', 'rules do not have', 'asker', 'no tool', 'key', 'cannot read a log', 'plain data', "not one of this toolbox"];
    return reasons.every((r, i) => r.includes(words[i]));
  });

  // The log is the same in every language: the same steps at the same times give the same head.
  await test('shared head: the same steps give the same log as in Python', async () => {
    const p = fresh();
    const box = toolbox(p, RULES, 'agent:a', { note: { fn: (a) => ({ did: a }), rule: 'free' }, pay: { fn: (a) => ({ did: a }), rule: 'money' } });
    const first = await box.call('note', { n: 1 }, 'a', T[0]);
    const id = box.ask('pay', { to: 'bob' }, 'p1', T[1]);
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK, T[2]);
    const second = await box.call('pay', { to: 'bob' }, 'p1', T[3]);
    return first.status === 'done' && second.status === 'done' && head(keeper.load(p)) === readFileSync(join(FIXTURE, 'fixture-head.txt'), 'utf8').trim();
  });

  // toolbox_again_*: a tool declared repeatable
  const leaveStarted = (p: string, id: string, at?: string): void => { keeper.update(p, (log) => gateStart(RULES, log, id, at ?? keeper.now(log))); };
  await test('rule: a repeatable call left started is asked again and runs; nothing else is', async () => {
    const p = fresh(); const ran: unknown[] = [];
    const box = boxWith(p, ran, 'agent:a', 0, { repeatable: true });
    const old = box.ask('note', { n: 7 }, 'k');
    leaveStarted(p, old);
    const story = await box.call('note', { n: 7 }, 'k');
    const stories = box.history();
    const size = keeper.load(p).length;
    const again = await box.call('note', { n: 7 }, 'k');
    return story.status === 'done' && story.id !== old && ran.length === 1 && stories.map((s) => s.status).join() === 'failed,done' &&
      stories[0].reason === LEFT_STARTED && box.stuck().length === 0 && again.id === story.id && keeper.load(p).length === size && keeper.audit(p, RULES).ok;
  });
  await test('rule: a tool not declared repeatable still needs a person; under an approval rule a new approval', async () => {
    const p = fresh(); const ran: unknown[] = [];
    const plain = boxWith(p, ran);
    const old = plain.ask('note', 1, 'k');
    leaveStarted(p, old);
    const stuck = await plain.call('note', 1, 'k');
    const box = toolbox(p, RULES, 'agent:b', { pay: { fn: (a) => { ran.push(a); return a; }, rule: 'money', repeatable: true } });
    const id = box.ask('pay', 9, 'p');
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK);
    leaveStarted(p, id);
    const pay = await box.call('pay', 9, 'p');
    return stuck.id === old && stuck.status === 'started' && pay.status === 'waiting' && pay.id !== id && pay.approved_by.length === 0 && ran.length === 0;
  });
  await test('rule: callers at once ask a call left started again once, and it runs once', async () => {
    const p = fresh(); const ran: unknown[] = [];
    const slow = async (a: unknown): Promise<unknown> => { ran.push(a); await new Promise((r) => setTimeout(r, 30)); return { did: a }; };
    const boxes = [0, 1, 2, 3].map(() => toolbox(p, RULES, 'agent:a', { note: { fn: slow, rule: 'free', repeatable: true } }));
    leaveStarted(p, boxes[0].ask('note', 1, 'k'));
    await Promise.all(boxes.map((b) => b.call('note', 1, 'k')));
    return boxes[0].history().map((s) => s.status).join() === 'failed,done' && ran.length === 1;
  });
  await test('shared head: asking again gives the same log as in Python', async () => {
    const p = fresh();
    const box = toolbox(p, RULES, 'agent:a', { note: { fn: (a) => ({ did: a }), rule: 'free', repeatable: true } });
    const id = box.ask('note', { n: 1 }, 'a', T[0]);
    leaveStarted(p, id, T[1]);
    const story = await box.call('note', { n: 1 }, 'a', T[2]);
    return story.status === 'done' && head(keeper.load(p)) === readFileSync(join(FIXTURE, 'fixture-head-again.txt'), 'utf8').trim();
  });

  await test('story: one call by key or id, nothing asked or run', async () => {
    const p = fresh(); const ran: unknown[] = [];
    const box = boxWith(p, ran);
    const id = box.ask('pay', 5, 'p');
    const other = box.ask('note', 1);
    const size = keeper.load(p).length;
    const none = await why(() => box.story('nothing'));
    return box.story('p').id === id && box.story('p').status === 'waiting' && box.story(other.slice(0, 12)).id === other &&
      none.includes('no call') && (await why(() => box.story(''))).includes('no call') && keeper.load(p).length === size && ran.length === 0;
  });

  // toolbox_refused_now_*: a tool that may be used only now and then
  await test('rule: a tool refused now runs nothing and keeps its approval; asking is not its business', async () => {
    const p = fresh(); const ran: unknown[] = []; let stage = 'preparing';
    const onlyPublishing = (): string | null => (stage === 'publishing' ? null : `the release is in ${stage}, not publishing`);
    const box = toolbox(p, RULES, 'agent:a', { publish: { fn: (a) => { ran.push(a); return 'out'; }, rule: 'money', onlyIf: onlyPublishing },
      note: { fn: (a) => a, rule: 'free', onlyIf: () => false } });
    const id = box.ask('publish', 1, 'p'); // asking early is allowed: that is how an approval is collected
    const early = (await box.call('publish', 1, 'p')).status === 'waiting';
    keeper.answer(p, RULES, 'approve', id, 'person:ana', SK);
    const size = keeper.load(p).length;
    const said = [await why(() => box.call('publish', 1, 'p')), await why(() => box.run(id)), await why(() => box.call('note', 1, 'n'))];
    const skipped = await box.runAllowed();
    const kept = skipped.length === 2 && skipped.every((s) => s.status === 'allowed') && skipped[0].approved_by.join() === 'person:ana' &&
      keeper.load(p).length === size + 1 && ran.length === 0;
    stage = 'publishing';
    const done = (await box.call('publish', 1, 'p')).status === 'done' && ran.length === 1;
    stage = 'announcing'; // a finished call is only read
    const read = (await box.call('publish', 1, 'p')).status === 'done' && ran.length === 1;
    return early && said[0].includes("'publish' is refused now: the release is in preparing, not publishing") && said[1] === said[0] &&
      said[2].includes("'note' is refused now: its onlyIf says no") && kept && done && read;
  });

  await test('timeline: tool calls and machine moves in order, the same as in Python', async () => {
    const got = timeline(join(FIXTURE, 'fixture-timeline-log.json'), RULES);
    const want = JSON.parse(readFileSync(join(FIXTURE, 'fixture-timeline.json'), 'utf8'));
    const norm = (x: unknown): string => JSON.stringify(x, (_k, v) => (v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).sort()) : v));
    return norm(got) === norm(want);
  });

  await test('an unknown tool option is refused, not dropped', async () => {
    const p = fresh();
    const said = await why(() => toolbox(p, RULES, 'agent:a', { note: { fn: (a: unknown) => a, rule: 'free', attempts: 3, wait: 200 } as unknown as Tool }));
    return said.includes("unknown option 'wait'") && said.includes('waitMs');
  });

  // retry had no test in TypeScript until 29 Nov 2026: the Python test, ported.
  await test('retry asks once more after a real failure of a repeatable tool', async () => {
    const p = fresh();
    let tries = 0; const sent: unknown[] = [];
    const box = toolbox(p, RULES, 'agent:a', {
      email: { fn: (a: unknown) => { tries++; if (tries <= 2) throw new Error('mail server down'); sent.push(a); return 'sent'; }, rule: 'free', repeatable: true },
      pay: { fn: (a: unknown) => a, rule: 'free' },
    });
    const first = await box.call('email', 'hi', 'e');
    const again = box.retry('e');
    const second = await box.call('email', 'hi', 'e');
    box.retry('e');
    const third = await box.call('email', 'hi', 'e');
    const statuses = box.history().filter((s) => s.key === 'e').map((s) => s.status).join();
    const refused = [await why(() => box.retry('e')), await why(() => box.retry('nothing')),
      await why(async () => { await box.call('pay', 1, 'p'); return box.retry('p'); })];
    return first.status === 'failed' && again.status === 'allowed' && again.key === 'e' && again.args === 'hi'
      && second.status === 'failed' && third.status === 'done' && sent.length === 1 && statuses === 'failed,failed,done'
      && refused[0].includes('not failed') && refused[1].includes('no call') && refused[2].includes('not repeatable');
  });

  await test('undefined in the args or the result of a call: the call is recorded, is safe to repeat, and the log goes on', async () => { // 24 Dec 2026
    const p = fresh(); let runs = 0;
    const box = toolbox(p, RULES, 'agent:a', { find: { fn: () => { runs++; return { rows: [], error: undefined }; }, rule: 'free' } });
    const first = await box.call('find', { name: 'x', limit: undefined }, 'k');
    const again = await box.call('find', { name: 'x', limit: undefined }, 'k');
    const other = await box.call('find', { name: 'y' }, 'k2');
    return first.status === 'done' && again.id === first.id && runs === 2 && other.status === 'done'
      && JSON.stringify([first.args, first.result]) === '[{"name":"x"},{"rows":[]}]' && keeper.audit(p, RULES).ok;
  });

  // A log in several files (7 Dec 2026): the cases of rollover.cases.ts, run here because the
  // runner takes the first test file of a brick only.
  const more = await rolloverCases();
  passed += more.passed; failed += more.failed;

  // Signed requests (13 Dec 2026): the cases of askers.cases.ts, run here for the same reason.
  const signed = await askersCases();
  passed += signed.passed; failed += signed.failed;

  console.log(`\n${passed}/${passed + failed} tests passed`);
  process.exit(failed > 0 ? 1 : 0);
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1;
run().then(() => { process.exitCode = 0; });
