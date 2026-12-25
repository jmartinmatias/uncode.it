/**
 * toolbox: a toolbox that signs its requests (specs/level-3/gate/SPEC.md, "Signed requests (13 Dec 2026)").
 *
 * The cases of implementations/python/level-5/toolbox/test_toolbox_askers.py, in TypeScript, and
 * one for a call left started and asked again. toolbox.test.ts runs them (the test runner starts
 * one file for each brick).
 */
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Chain, head } from '../../level-1/chain/index';
import { publicKey, sign } from '../../level-1/signature/index';
import * as gate from '../../level-3/gate/index';
import * as keeper from '../../level-4/keeper/index';
import { toolbox, ToolboxError, type Rules, type Tool, type Toolbox } from './index';

const SA = '11'.repeat(32), SB = '22'.repeat(32), SC = '33'.repeat(32); // test keys, used nowhere else
const PA = publicKey(SA), PB = publicKey(SB);
const BOT = 'agent:a', ANA = 'person:ana', BO = 'person:bo';
const RULES: Rules = { free: { approval: false, askers: { [BOT]: PA } },
  money: { approval: true, approvers: [ANA, BO], keys: { [ANA]: PB, [BO]: PA }, askers: { [BOT]: PA } } };
const PLAIN: Rules = { free: { approval: false }, money: { approval: true, approvers: [ANA] } };

const fresh = (limit?: number): string => { const p = join(mkdtempSync(join(tmpdir(), 'toolbox-askers-')), 'log.json'); keeper.init(p, limit); return p; };
const boxWith = (path: string, ran: unknown[], secret?: string | null, failTimes = 0, extra: Partial<Tool> = {}, rules: Rules = RULES): Toolbox => {
  const note = (args: unknown): unknown => {
    ran.push(args);
    if (ran.length <= failTimes) throw new Error('not yet');
    return { did: args };
  };
  return toolbox(path, rules, BOT, { note: { fn: note, rule: 'free', ...extra }, pay: { fn: note, rule: 'money' } }, secret);
};
const why = async (fn: () => unknown): Promise<string> => {
  try { await fn(); return 'accepted'; } catch (e) { return e instanceof ToolboxError ? e.message : 'not a ToolboxError: ' + (e as Error).message; }
};
type Detail = { kind?: string; sig?: unknown; data?: unknown };
const detailOf = (link: Chain[number]): Detail => (link.entry as { detail: Detail }).detail;
/** The signatures of the requests of a file, in order (undefined for a request with none). */
const sigs = (log: Chain): unknown[] => log.filter((link) => detailOf(link).kind === 'request').map((link) => detailOf(link).sig);
/** Whether every request of the file is signed by SA for the place it stands at. */
const signedInPlace = (log: Chain): boolean => log.every((link) => {
  const e = link.entry as { who: string; what: string; rule: string; when: string };
  return detailOf(link).kind !== 'request' || detailOf(link).sig === sign(gate.requestMessage(link.prev, e.who, e.what, e.rule, e.when, detailOf(link).data ?? null), SA);
});

export async function askersCases(): Promise<{ passed: number; failed: number }> {
  let passed = 0, failed = 0;
  const test = async (name: string, fn: () => boolean | Promise<boolean>): Promise<void> => {
    let ok = false, note = '';
    try { ok = await fn(); } catch (e) { note = ' — ' + (e as Error).message; }
    console.log(`${ok ? '✅' : '❌'} ${name}${note}`);
    if (ok) passed++; else failed++;
  };

  await test('askers: with its key the toolbox asks and runs, and its key approves nothing under another name', async () => {
    const p = fresh(), ran: unknown[] = [];
    const box = boxWith(p, ran, SA);
    const first = await box.call('note', { n: 1 }, 'a');
    const story = await box.call('pay', { n: 2 }, 'b');
    let own = '';
    try { keeper.answer(p, RULES, 'approve', story.id, BO, SA); } catch (e) { own = (e as Error).message; } // the toolbox's own key under another name
    keeper.answer(p, RULES, 'approve', story.id, ANA, SB);
    const paid = await box.call('pay', { n: 2 }, 'b');
    return first.status === 'done' && story.status === 'waiting' && own === 'gate: self approval' && paid.status === 'done'
      && JSON.stringify(ran) === '[{"n":1},{"n":2}]' && keeper.audit(p, RULES).ok && sigs(keeper.load(p)).length === 2 && signedInPlace(keeper.load(p));
  });

  await test('askers: without a key or with another key nothing is asked or run', async () => {
    const p = fresh(), ran: unknown[] = [];
    const said = [await why(() => boxWith(p, ran).call('note', { n: 1 }, 'a')), await why(() => boxWith(p, ran, null).call('note', { n: 1 }, 'a')),
      await why(() => boxWith(p, ran, SC).call('note', { n: 1 }, 'a')), await why(() => boxWith(p, ran, SC).ask('pay', { n: 1 }))];
    return said.every((message) => message === 'gate: bad signature') && ran.length === 0 && keeper.load(p).length === 0;
  });

  await test('askers: a secret that is not a key is refused when the toolbox is made', async () =>
    (await why(() => boxWith(fresh(), [], 'not a key'))) === 'toolbox: that is not a signing key'
      && (await why(() => boxWith(fresh(), [], ''))) === 'toolbox: that is not a signing key');

  await test('askers: the same key twice is one signed request', async () => {
    const p = fresh(), ran: unknown[] = [];
    const box = boxWith(p, ran, SA);
    const first = await box.call('note', { n: 1 }, 'a');
    return (await box.call('note', { n: 1 }, 'a')).id === first.id && ran.length === 1 && keeper.requests(p, RULES).length === 1;
  });

  await test('askers: a retry after a failure is a new signed request', async () => {
    const p = fresh(), ran: unknown[] = [];
    const box = boxWith(p, ran, SA, 1, { repeatable: true });
    const first = await box.call('note', { n: 1 }, 'a');
    const again = box.retry('a');
    const outcome = await box.run(again.id);
    const asks = sigs(keeper.load(p));
    return first.status === 'failed' && again.status === 'allowed' && outcome.ok && ran.length === 2
      && asks.length === 2 && asks[0] !== asks[1] && signedInPlace(keeper.load(p)) && keeper.audit(p, RULES).ok;
  });

  await test('askers: a retry without the key is refused and writes nothing', async () => {
    const p = fresh(), ran: unknown[] = [];
    await boxWith(p, ran, SA, 1, { repeatable: true }).call('note', { n: 1 }, 'a');
    const size = keeper.load(p).length;
    return (await why(() => boxWith(p, ran, null, 0, { repeatable: true }).retry('a'))) === 'gate: bad signature' && keeper.load(p).length === size && ran.length === 1;
  });

  await test('askers: a call left started is closed and asked again with a signature for the head after the failure', async () => {
    const p = fresh(), ran: unknown[] = [];
    const box = boxWith(p, ran, SA, 0, { repeatable: true });
    const id = box.ask('note', { n: 1 }, 'a');
    keeper.update(p, (log) => gate.start(RULES, log, id, keeper.now(log)), undefined, RULES); // the process died while the tool ran
    const size = keeper.load(p).length;
    const unsigned = await why(() => boxWith(p, ran, null, 0, { repeatable: true }).call('note', { n: 1 }, 'a'));
    const untouched = keeper.load(p).length === size && ran.length === 0; // the failure is not written without its request
    const story = await box.call('note', { n: 1 }, 'a');
    const log = keeper.load(p);
    return unsigned === 'gate: bad signature' && untouched && story.status === 'done' && story.id !== id && ran.length === 1
      && detailOf(log[2]).kind === 'failure' && detailOf(log[3]).kind === 'request' && log[3].prev === log[2].seal && log[3].seal === story.id
      && sigs(log).length === 2 && signedInPlace(log) && keeper.audit(p, RULES).ok;
  });

  await test('askers: it goes on signing in a new file, and a call finished in an old one is found, not run again', async () => {
    const p = fresh(4), ran: unknown[] = [];
    const box = boxWith(p, ran, SA);
    for (let n = 0; n < 8; n++) if ((await box.call('note', { n }, `k${n}`)).status !== 'done') return false;
    const rolled = keeper.parts(p).length >= 3 && keeper.audit(p, RULES).ok && ran.length === 8 && keeper.parts(p).every(signedInPlace);
    return rolled && (await boxWith(p, ran, SA).call('note', { n: 0 }, 'k0')).status === 'done' && ran.length === 8;
  });

  await test('askers: after a roll-over the toolbox\'s key still approves nothing under another name', async () => {
    const p = fresh(4), ran: unknown[] = [];
    const box = boxWith(p, ran, SA);
    const story = await box.call('pay', { n: 0 }, 'p');
    for (let n = 0; n < 4; n++) await box.call('note', { n }, `k${n}`);
    let own = '';
    try { keeper.answer(p, RULES, 'approve', story.id, BO, SA); } catch (e) { own = (e as Error).message; }
    keeper.answer(p, RULES, 'approve', story.id, ANA, SB);
    return keeper.parts(p).length >= 3 && own === 'gate: self approval' && (await box.call('pay', { n: 0 }, 'p')).status === 'done' && keeper.audit(p, RULES).ok;
  });

  await test('askers: under rules without askers a toolbox is as before, with a key or without', async () => {
    const p = fresh(), q = fresh(), at = '2026-12-13T10:00:00Z';
    const plain = boxWith(p, [], undefined, 0, {}, PLAIN), keyed = boxWith(q, [], SA, 0, {}, PLAIN);
    const a = await plain.call('note', { n: 1 }, 'a', at), b = await keyed.call('note', { n: 1 }, 'a', at);
    const first = detailOf(keeper.load(p)[0]);
    return a.status === 'done' && b.status === 'done' && !('sig' in first) && typeof detailOf(keeper.load(q)[0]).sig === 'string'
      && head(keeper.load(p).slice(0, 1)) === head(gate.request(PLAIN, [], BOT, 'note', 'free', at, { tool: 'note', args: { n: 1 }, key: 'a' }))
      && keeper.audit(p, PLAIN).ok && keeper.audit(q, PLAIN).ok;
  });

  // A rule names the log it is for (25 Dec 2026; specs/level-3/gate/SPEC.md).
  await test('log: a call approved in one log and copied into a new log of another name is not run there', async () => {
    const named = (log: string): Rules => ({ free: { ...RULES.free, stamped: true, log }, money: { ...RULES.money, stamped: true, log } });
    const ours = named('tools-2026'), theirs = named('tools-2027'), p = fresh(), q = fresh(), ran: unknown[] = [];
    const box = boxWith(p, ran, SA, 0, {}, ours);
    const story = await box.call('pay', { n: 1 }, 'a');
    keeper.answer(p, ours, 'approve', story.id, ANA, SB);
    keeper.save(q, keeper.load(p)); // the request and its approval, copied before the first log acts on them
    const paid = await box.call('pay', { n: 1 }, 'a'), noted = await box.call('note', { n: 2 }, 'b');
    const said = [await why(() => boxWith(q, ran, SA, 0, {}, theirs).call('pay', { n: 1 }, 'a')), await why(() => boxWith(q, ran, SA, 0, {}, theirs).call('note', { n: 3 }, 'c'))];
    const stamps = keeper.load(p).filter((link) => detailOf(link).kind === 'request').map((link) => (detailOf(link) as { stamp?: unknown }).stamp);
    return story.status === 'waiting' && paid.status === 'done' && noted.status === 'done' && keeper.audit(p, ours).ok
      && stamps.join() === [ours.money, ours.free].map(gate.ruleStamp).join()
      && said.every((message) => message === 'gate: the log does not check out') && JSON.stringify(ran) === '[{"n":1},{"n":2}]'
      && keeper.load(q).length === 2 && keeper.audit(q, theirs).reason === 'rule does not match its stamp';
  });

  return { passed, failed };
}
