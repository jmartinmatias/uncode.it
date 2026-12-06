/**
 * gate — Level 3 Primitive
 *
 * An action runs only when its rule allows it. A rule may demand an approval from someone other
 * than the requester. Every request, approval, denial and completion is a level 2 record
 * (specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
 */
import { Chain } from '../../level-1/chain/index';
import { verify } from '../../level-1/signature/index';
import { Check, DecisionRecord, add, check, make } from '../../level-2/record/index';

/** approvers: who may approve; empty or absent means anyone other than the requester.
 *  keys: who -> public key; when given, every approval or denial must be signed by a listed approver. */
export interface Rule { approval: boolean; approvers?: readonly string[]; keys?: Readonly<Record<string, string>>; /** how many different people must approve; 1 when absent */ needs?: number;
  /** true when someone other than the requester must record a passing check first; checkers: who may (empty: anyone else) */
  check?: boolean; checkers?: readonly string[] }
export type Rules = Readonly<Record<string, Rule>>;
export type Status = 'allowed' | 'waiting' | 'denied' | 'started' | 'done' | 'failed' | 'unknown';
export interface Audit { ok: boolean; at: number; reason: string }

/** What an approver signs: the decision, the request it answers, who they are, and when. */
export const approvalMessage = (kind: 'approval' | 'denial', id: string, who: string, when: string): string[] => ['uncode-gate', kind, id, who, when];

/** What a checker signs: the request, who they are, when, whether it passed, and what they saw. */
export const checkMessage = (id: string, who: string, when: string, passed: boolean, evidence: unknown): unknown[] => ['uncode-gate', 'check', id, who, when, passed, evidence];

interface Req { who: string; rule: string; status: Status; approved: string[]; checked: boolean | null }
type State = Map<string, Req>;

const has = (rules: Rules, rule: string): boolean => Object.prototype.hasOwnProperty.call(rules, rule);
const needs = (rules: Rules, rule: string): boolean => has(rules, rule) && rules[rule].approval === true;
const checks = (rules: Rules, rule: string): boolean => has(rules, rule) && rules[rule].check === true;
const count = (rules: Rules, rule: string): number => { const n = rules[rule]?.needs; return typeof n === 'number' && Number.isInteger(n) && n > 1 ? n : 1; };

/** A rule whose `approval` and `check`, when given, are true or false. Until 6 Dec 2026 anything else
 * was read as "no": `approval: 1` or `"true"` meant no approval was needed. Such a rule is now
 * refused, not guessed at. */
function wellFormed(rule: unknown): boolean {
  if (typeof rule !== 'object' || rule === null || Array.isArray(rule)) return false;
  const r = rule as Record<string, unknown>;
  return ['approval', 'check'].every((flag) => !(flag in r) || typeof r[flag] === 'boolean');
}

/** Apply one record to the state. Returns the reason it is refused, or '' when accepted. */
function step(rules: Rules, state: State, r: DecisionRecord, seal: string): string {
  const d = r.detail as { kind?: unknown; ref?: unknown; sig?: unknown; passed?: unknown; evidence?: unknown } | null;
  const kind = typeof d === 'object' && d !== null ? d.kind : undefined;
  if (kind === 'request') {
    if (!has(rules, r.rule)) return 'unknown rule';
    if (!wellFormed(rules[r.rule])) return 'rule is not well formed';
    const listed = new Set(rules[r.rule].approvers ?? []);
    const usable = listed.size - (listed.has(r.who) ? 1 : 0);
    if (needs(rules, r.rule) && listed.size > 0 && count(rules, r.rule) > usable) return 'rule asks for more approvers than it lists';
    state.set(seal, { who: r.who, rule: r.rule, status: needs(rules, r.rule) || checks(rules, r.rule) ? 'waiting' : 'allowed', approved: [], checked: null });
    return '';
  }
  if (kind !== 'approval' && kind !== 'denial' && kind !== 'check' && kind !== 'start' && kind !== 'done' && kind !== 'failure') return 'not a gate record';
  const q = typeof d!.ref === 'string' ? state.get(d!.ref) : undefined;
  if (!q) return 'no such request';
  if (kind === 'start' || kind === 'done' || kind === 'failure') {
    const ready = kind === 'start' ? ['allowed'] : kind === 'done' ? ['allowed', 'started'] : ['started'];
    if (!ready.includes(q.status)) return kind === 'failure' ? 'not started' : 'not allowed';
    if (r.who !== q.who) return 'wrong actor';
    q.status = kind === 'start' ? 'started' : kind === 'done' ? 'done' : 'failed';
    return '';
  }
  if (kind === 'check') {
    if (!checks(rules, q.rule)) return 'no check needed';
    if (q.status !== 'waiting') return 'already decided';
    if (r.who === q.who) return 'self check';
    const checkers = rules[q.rule].checkers ?? [];
    if (checkers.length > 0 && !checkers.includes(r.who)) return 'not a checker';
    if (typeof d!.passed !== 'boolean') return 'not a gate record';
    const ckeys = rules[q.rule].keys ?? {};
    if (Object.keys(ckeys).length > 0) {
      if (!Object.prototype.hasOwnProperty.call(ckeys, r.who)) return 'no key for checker';
      if (!verify(checkMessage(d!.ref as string, r.who, r.when, d!.passed, d!.evidence ?? null), d!.sig, ckeys[r.who])) return 'bad signature';
    }
    q.checked = d!.passed;
    if (d!.passed && !needs(rules, q.rule)) q.status = 'allowed';
    return '';
  }
  if (!needs(rules, q.rule)) return 'no approval needed';
  if (q.status !== 'waiting') return 'already decided';
  if (r.who === q.who) return 'self approval';
  const approvers = rules[q.rule].approvers ?? [];
  if (approvers.length > 0 && !approvers.includes(r.who)) return 'not an approver';
  const keys = rules[q.rule].keys ?? {};
  if (Object.keys(keys).length > 0) {
    if (!Object.prototype.hasOwnProperty.call(keys, r.who)) return 'no key for approver';
    if (!verify(approvalMessage(kind, d!.ref as string, r.who, r.when), d!.sig, keys[r.who])) return 'bad signature';
  }
  if (kind === 'denial') { q.status = 'denied'; return ''; }
  if (checks(rules, q.rule) && q.checked !== true) return 'not checked';
  if (q.approved.includes(r.who)) return 'already approved by this person';
  q.approved.push(r.who);
  if (q.approved.length >= count(rules, q.rule)) q.status = 'allowed';
  return '';
}

function replay(rules: Rules, log: Chain): { state: State; at: number; reason: string } {
  const state: State = new Map();
  for (let at = 0; at < log.length; at++) {
    const reason = step(rules, state, log[at].entry as DecisionRecord, log[at].seal);
    if (reason) return { state, at, reason };
  }
  return { state, at: log.length, reason: '' };
}

/** Replay the whole log against the rules: the first entry that should not be there. */
export function audit(rules: Rules, log: Chain): Audit {
  const c: Check = check(log);
  if (!c.ok) return c;
  const { at, reason } = replay(rules, log);
  return reason ? { ok: false, at, reason } : { ok: true, at: -1, reason: '' };
}

function stateOf(rules: Rules, log: Chain): State {
  if (!audit(rules, log).ok) throw new Error('gate: the log does not check out');
  return replay(rules, log).state;
}

function put(rules: Rules, log: Chain, r: DecisionRecord): Chain {
  const reason = step(rules, stateOf(rules, log), r, '');
  if (reason) throw new Error('gate: ' + reason);
  return add(log, r);
}

/** Ask to do something under a rule. The id of the request is the head of the log returned. */
export const request = (rules: Rules, log: Chain, who: string, what: string, rule: string, when: string, data: unknown = null): Chain =>
  put(rules, log, make(who, what, rule, when, { kind: 'request', data }));

function answer(rules: Rules, log: Chain, who: string, id: string, when: string, kind: 'approval' | 'denial', sig?: string): Chain {
  const q = stateOf(rules, log).get(id);
  if (!q) throw new Error('gate: no such request');
  return put(rules, log, make(who, kind === 'approval' ? 'approve' : 'deny', q.rule, when, sig === undefined ? { kind, ref: id } : { kind, ref: id, sig }));
}
/** Record that who ran the request's check and whether it passed, with what they saw.
 *  sig: the checker's signature of checkMessage(...), when the rule lists keys. */
export function checked(rules: Rules, log: Chain, who: string, id: string, when: string, passed: boolean, evidence: unknown = null, sig?: string): Chain {
  const q = stateOf(rules, log).get(id);
  if (!q) throw new Error('gate: no such request');
  const detail: Record<string, unknown> = { kind: 'check', ref: id, passed, evidence };
  if (sig !== undefined) detail.sig = sig;
  return put(rules, log, make(who, 'check', q.rule, when, detail));
}

/** sig: the approver's signature of approvalMessage('approval', id, who, when), when the rule lists keys. */
export const approve = (rules: Rules, log: Chain, who: string, id: string, when: string, sig?: string): Chain => answer(rules, log, who, id, when, 'approval', sig);
export const deny = (rules: Rules, log: Chain, who: string, id: string, when: string, sig?: string): Chain => answer(rules, log, who, id, when, 'denial', sig);

function own(rules: Rules, log: Chain, id: string, when: string, what: string, detail: Record<string, unknown>): Chain {
  const q = stateOf(rules, log).get(id);
  if (!q) throw new Error('gate: no such request');
  return put(rules, log, make(q.who, what, q.rule, when, detail));
}

/** Record that the requester is about to act on the outside world. Refused unless the request is
 *  allowed, and refused a second time: an action starts at most once. */
export const start = (rules: Rules, log: Chain, id: string, when: string): Chain => own(rules, log, id, when, 'start', { kind: 'start', ref: id });

/** Record that the requester carried the action out, with what came back if given (pass it as a
 *  one-item list, so that a result of null can be told from no result). Refused unless allowed or started. */
export const done = (rules: Rules, log: Chain, id: string, when: string, result?: readonly [unknown]): Chain =>
  own(rules, log, id, when, 'done', result ? { kind: 'done', ref: id, result: result[0] } : { kind: 'done', ref: id });

/** Record that a started action did not complete, or that its outcome is unknown. Final. */
export const fail = (rules: Rules, log: Chain, id: string, when: string, reason: string): Chain =>
  own(rules, log, id, when, 'fail', { kind: 'failure', ref: id, reason });

export const status = (rules: Rules, log: Chain, id: string): Status => stateOf(rules, log).get(id)?.status ?? 'unknown';

/** Who has approved the request so far, in order. */
export const approvals = (rules: Rules, log: Chain, id: string): string[] => [...(stateOf(rules, log).get(id)?.approved ?? [])];

export interface RequestInfo { id: string; who: string; what: string; rule: string; when: string; data: unknown; status: Status; approvals: string[]; checked: boolean | null }

/** Every request in the log, oldest first, with where it stands and who has approved it. */
export function requests(rules: Rules, log: Chain): RequestInfo[] {
  const state = stateOf(rules, log);
  const out: RequestInfo[] = [];
  for (const link of log) {
    const e = link.entry as DecisionRecord;
    const d = e.detail as { kind?: unknown; data?: unknown } | null;
    if (typeof d === 'object' && d !== null && d.kind === 'request') {
      const q = state.get(link.seal)!;
      out.push({ id: link.seal, who: e.who, what: e.what, rule: e.rule, when: e.when, data: d.data ?? null, status: q.status, approvals: [...q.approved], checked: q.checked });
    }
  }
  return out;
}

export default { request, approve, deny, checked, start, done, fail, status, audit, approvals, requests, approvalMessage, checkMessage };
