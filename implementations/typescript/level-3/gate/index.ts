/**
 * gate — Level 3 Primitive
 *
 * An action runs only when its rule allows it. A rule may demand an approval from someone other
 * than the requester. Every request, approval, denial and completion is a level 2 record
 * (specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
 */
import { hash as hashValue } from '../../level-0/hash/index';
import { Chain, head } from '../../level-1/chain/index';
import { verify } from '../../level-1/signature/index';
import { Check, DecisionRecord, add, check, isWhen, make } from '../../level-2/record/index';

/** approvers: who may approve; empty or absent means anyone other than the requester.
 *  keys: who -> public key; when given, every approval or denial must be signed by a listed approver. */
export interface Rule { approval: boolean; approvers?: readonly string[]; keys?: Readonly<Record<string, string>>; /** how many different people must approve; 1 when absent */ needs?: number;
  /** true when someone other than the requester must record a passing check first; checkers: who may (empty: anyone else) */
  check?: boolean; checkers?: readonly string[];
  /** who -> public key (13 Dec 2026). Given: only the people listed may ask under the rule, and every
   *  request is signed by its asker for its place in the log, the seal of the record before it.
   *  Whoever holds the asker's key may then not approve, deny or check that request under any name
   *  the rule lists a key for. */
  askers?: Readonly<Record<string, string>> | null;
  /** true (24 Dec 2026): every request under the rule carries the stamp of the rule, and is refused
   *  when that is not the stamp of the rule it is judged by. A request that carries a stamp is held
   *  to it under any rule. */
  stamped?: boolean;
  /** the name of the one log the rule is for (25 Dec 2026); only with stamped: true. It is part of
   *  the stamp, so a request asked in one log is refused under rules that name another. Rules that
   *  name two logs are refused together. */
  log?: string | null }
export type Rules = Readonly<Record<string, Rule>>;
export type Status = 'allowed' | 'waiting' | 'denied' | 'started' | 'done' | 'failed' | 'unknown';
export interface Audit { ok: boolean; at: number; reason: string }

/** What an approver signs: the decision, the request it answers, who they are, and when.
 *  until (27 Dec 2026): the last time an approval is good, for one that has an end; it is signed too. */
export const approvalMessage = (kind: 'approval' | 'denial', id: string, who: string, when: string, until: string | null = null): string[] =>
  ['uncode-gate', kind, id, who, when, ...(until === null ? [] : [until])];

/** What a checker signs: the request, who they are, when, whether it passed, and what they saw. */
export const checkMessage = (id: string, who: string, when: string, passed: boolean, evidence: unknown): unknown[] => ['uncode-gate', 'check', id, who, when, passed, evidence];

/** What an asker signs: the place in the log the request is asked at (the seal of the record before
 *  it), who they are, what they ask, under which rule, when, and the data of the request. A
 *  signature made for one place is good at no other, so a signed request copied to another place is
 *  refused. The first place of every log is the same (64 zeros): what tells two logs apart is `log`
 *  in the rule. */
export const requestMessage = (after: string, who: string, what: string, rule: string, when: string, data: unknown, stamp?: unknown): unknown[] =>
  stamp === undefined || stamp === null ? ['uncode-gate', 'request', after, who, what, rule, when, data] : ['uncode-gate', 'request', after, who, what, rule, when, data, stamp];

/** who is null for a request that finished in an older file of the log: a carry record holds its
 *  rule and how it ended, not who asked. */
interface Req { who: string | null; rule: string; status: Status; approved: string[]; checked: boolean | null; until: (string | null)[] }
type State = Map<string, Req>;

const has = (rules: Rules, rule: string): boolean => Object.prototype.hasOwnProperty.call(rules, rule);
const needs = (rules: Rules, rule: string): boolean => has(rules, rule) && rules[rule].approval === true;
const checks = (rules: Rules, rule: string): boolean => has(rules, rule) && rules[rule].check === true;
const count = (rules: Rules, rule: string): number => { const n = rules[rule]?.needs; return typeof n === 'number' && Number.isInteger(n) && n > 1 ? n : 1; };

const owns = (table: unknown, name: string): boolean => typeof table === 'object' && table !== null && Object.prototype.hasOwnProperty.call(table, name);
/** The askers a rule lists; none when it lists none, or has an empty table. */
const askersOf = (rules: Rules, rule: string): Record<string, unknown> => {
  const askers = has(rules, rule) ? (rules[rule] as { askers?: unknown } | null)?.askers : null;
  return typeof askers === 'object' && askers !== null && !Array.isArray(askers) ? (askers as Record<string, unknown>) : {};
};
/** Whether `who`, deciding on a request, holds the key its asker asked with. */
function ownKey(rules: Rules, rule: string, who: string, asker: string | null): boolean {
  const keys = rules[rule].keys ?? {}, askers = askersOf(rules, rule);
  if (asker === null || !owns(keys, who) || !owns(askers, asker)) return false;
  const mine: unknown = keys[who];
  return mine !== null && mine !== undefined && mine === askers[asker];
}

/** The log a rule names, or null. Only a text that is not empty is a name, and not one that holds a lone
 *  surrogate or U+FFFD: the hash reads what is not valid text as U+FFFD, and Go's JSON reader does so
 *  before Go sees it, so two such names could have one stamp. */
const logName = (rule: unknown): string | null => {
  const name: unknown = typeof rule === 'object' && rule !== null && !Array.isArray(rule) ? (rule as { log?: unknown }).log : null;
  return typeof name === 'string' && name.length > 0 && !/[\uD800-\uDFFF\uFFFD]/u.test(name) ? name : null;
};

/** Whether the key listed for `who` is the key of someone who has approved already: two names with
 *  one key are one party, and count once (25 Dec 2026). */
function keyUsed(rules: Rules, rule: string, who: string, approved: string[]): boolean {
  const keys = rules[rule].keys ?? {};
  return owns(keys, who) && approved.some((a) => owns(keys, a) && keys[a] === keys[who]);
}

/** The stamp of a rule: the level 0 hash of what the gate reads of it, each part in one form (a list
 *  as it is written, a table by its names, `needs` as the count it means). */
export function ruleStamp(rule: Rule): string {
  const r = rule as unknown as Record<string, unknown>;
  const listed = (name: string): unknown[] => (Array.isArray(r[name]) ? [...(r[name] as unknown[])] : []);
  const table = (name: string): Record<string, unknown> => (typeof r[name] === 'object' && r[name] !== null && !Array.isArray(r[name]) ? { ...(r[name] as object) } : {});
  return hashValue(['uncode-gate', 'rule', {
    approval: r.approval === true, approvers: listed('approvers'), askers: table('askers'), check: r.check === true, checkers: listed('checkers'),
    keys: table('keys'), needs: count({ r: rule }, 'r'), stamped: r.stamped === true,
    ...(logName(rule) === null ? {} : { log: logName(rule) }) }]); // left out when the rule names none: the stamp is then what it was
}

/** The stamp a request under this rule must carry, or null when the rule asks for none. */
export const stampFor = (rules: Rules, rule: string): string | null =>
  has(rules, rule) && wellFormed(rules[rule]) && rules[rule].stamped === true ? ruleStamp(rules[rule]) : null;

const RULE_NAMES = ['approval', 'approvers', 'needs', 'keys', 'check', 'checkers', 'askers', 'stamped', 'log'];

/** A rule whose `approval` and `check`, when given, are true or false. Until 6 Dec 2026 anything else
 * was read as "no": `approval: 1` or `"true"` meant no approval was needed. Such a rule is now
 * refused, not guessed at. `askers`, when given, is a table of texts (13 Dec 2026). */
function wellFormed(rule: unknown): boolean {
  if (typeof rule !== 'object' || rule === null || Array.isArray(rule)) return false;
  const r = rule as Record<string, unknown>;
  // (25 Dec 2026) A rule that says who approves, or how many, and leaves out whether an approval is
  // wanted was read as "no approval": one forgotten or misspelled word and the action ran at once.
  // The same for who checks. Such a rule contradicts itself and is refused.
  const given = (name: string): boolean => r[name] !== undefined && r[name] !== null;
  if (!('approval' in r) && (given('approvers') || given('needs'))) return false;
  if (!('check' in r) && given('checkers')) return false;
  const askers = r.askers;
  if (askers !== null && askers !== undefined
    && !(typeof askers === 'object' && !Array.isArray(askers) && Object.values(askers as object).every((key) => typeof key === 'string'))) return false;
  if (r.log !== null && r.log !== undefined && (logName(rule) === null || r.stamped !== true)) return false; // a name no stamp covers would promise what it does not give
  // (25 Dec 2026) Every rule is read as strictly as a stamped one: its lists are lists of texts and its
  // keys a table of texts. Until then `approvers: 'person:ana'`, one text where a list belongs, let
  // anyone approve whose name is a part of it ('person', 'ana'), and `keys: []` asked for no
  // signature. Go's rules are typed and refused both. A name that is one of the gate's in other
  // letters ('Approval') is refused too: it was a remark here and a field to Go.
  const texts = (xs: unknown[]): boolean => xs.every((x) => typeof x === 'string');
  for (const name of ['approvers', 'checkers']) {
    if (r[name] !== null && r[name] !== undefined && !(Array.isArray(r[name]) && texts(r[name] as unknown[]))) return false;
  }
  const keys = r.keys;
  if (keys !== null && keys !== undefined && !(typeof keys === 'object' && !Array.isArray(keys) && texts(Object.values(keys as object)))) return false;
  if (Object.keys(r).some((name) => !RULE_NAMES.includes(name) && RULE_NAMES.includes(name.toLowerCase()))) return false;
  // (24 Dec 2026) A count above the largest whole number every language reads back as written is
  // refused: this reader takes 2**53 + 1 for 2**53, so the stamp of the rule differed from Python's.
  if (typeof r.needs === 'number' && Number.isInteger(r.needs) && r.needs > Number.MAX_SAFE_INTEGER) return false;
  return ['approval', 'check', 'stamped'].every((flag) => !(flag in r) || typeof r[flag] === 'boolean');
}

/** What a record that answers a request says it is, by the kind in its detail. */
const WORDS = { approval: 'approve', denial: 'deny', check: 'check', start: 'start', done: 'done', failure: 'fail' };

/** Take out the approvals whose end is before `when` (27 Dec 2026). An allowed request that then has
 *  too few waits again, and whoever approved it may approve it again. What has started stays. */
function lapse(rules: Rules, q: Req, when: string): void {
  if ((q.status !== 'waiting' && q.status !== 'allowed') || !q.until.some((end) => end !== null && end < when)) return;
  const good = q.until.map((end) => end === null || end >= when);
  q.approved = q.approved.filter((_, i) => good[i]);
  q.until = q.until.filter((_, i) => good[i]);
  if (q.approved.length < count(rules, q.rule)) q.status = 'waiting';
}

/** Apply one record to the state. Returns the reason it is refused, or '' when accepted.
 *  `after` is the seal of the record before this one: the place a signed request is signed for. */
function step(rules: Rules, state: State, r: DecisionRecord, seal: string, after: string): string {
  const d = r.detail as { kind?: unknown; ref?: unknown; sig?: unknown; passed?: unknown; evidence?: unknown; data?: unknown; stamp?: unknown; until?: unknown } | null;
  const kind = typeof d === 'object' && d !== null ? d.kind : undefined;
  if (kind === 'request') {
    if (!has(rules, r.rule)) return 'unknown rule';
    if (!wellFormed(rules[r.rule])) return 'rule is not well formed';
    const listed = new Set(rules[r.rule].approvers ?? []);
    const usable = listed.size - (listed.has(r.who) ? 1 : 0);
    if (needs(rules, r.rule) && listed.size > 0 && count(rules, r.rule) > usable) return 'rule asks for more approvers than it lists';
    const name = logName(rules[r.rule]);
    if (name !== null && Object.values(rules).some((other) => logName(other) !== null && logName(other) !== name)) return 'rules name more than one log';
    const stamp: unknown = d!.stamp ?? null;
    if (stamp === null && rules[r.rule].stamped === true) return 'no rule stamp';
    if (stamp !== null && stamp !== ruleStamp(rules[r.rule])) return 'rule does not match its stamp';
    const askers = askersOf(rules, r.rule);
    if (Object.keys(askers).length > 0) {
      if (!owns(askers, r.who)) return 'no key for asker';
      if (!verify(requestMessage(after, r.who, r.what, r.rule, r.when, d!.data ?? null, stamp), d!.sig, askers[r.who])) return 'bad signature';
    }
    state.set(seal, { who: r.who, rule: r.rule, status: needs(rules, r.rule) || checks(rules, r.rule) ? 'waiting' : 'allowed', approved: [], checked: null, until: [] });
    return '';
  }
  if (kind !== 'approval' && kind !== 'denial' && kind !== 'check' && kind !== 'start' && kind !== 'done' && kind !== 'failure') return 'not a gate record';
  const q = typeof d!.ref === 'string' ? state.get(d!.ref) : undefined;
  if (!q) return 'no such request';
  // (25 Dec 2026) The record's own words say what its detail says: a signed approval could be
  // sealed again as a record that reads "deny" under another rule, and the audit passed it.
  if (r.what !== WORDS[kind] || r.rule !== q.rule) return 'not a gate record';
  lapse(rules, q, r.when);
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
    if (r.who === q.who || ownKey(rules, q.rule, r.who, q.who)) return 'self check';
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
  if (q.status !== 'waiting' && !(kind === 'denial' && q.status === 'allowed')) return 'already decided'; // a no counts until the action starts (27 Dec 2026)
  if (r.who === q.who || ownKey(rules, q.rule, r.who, q.who)) return 'self approval';
  const approvers = rules[q.rule].approvers ?? [];
  if (approvers.length > 0 && !approvers.includes(r.who)) return 'not an approver';
  const until = kind === 'approval' ? d!.until ?? null : null;
  if (until !== null && !isWhen(until)) return 'not a gate record';
  const keys = rules[q.rule].keys ?? {};
  if (Object.keys(keys).length > 0) {
    if (!Object.prototype.hasOwnProperty.call(keys, r.who)) return 'no key for approver';
    if (!verify(approvalMessage(kind, d!.ref as string, r.who, r.when, until), d!.sig, keys[r.who])) return 'bad signature';
  }
  if (kind === 'denial') { q.status = 'denied'; return ''; }
  if (checks(rules, q.rule) && q.checked !== true) return 'not checked';
  if (q.approved.includes(r.who)) return 'already approved by this person';
  if (keyUsed(rules, q.rule, r.who, q.approved)) return 'already approved with this key';
  q.approved.push(r.who);
  q.until.push(until);
  if (q.approved.length >= count(rules, q.rule)) q.status = 'allowed';
  return '';
}

// ---- a log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files") ----
// A keeper may go on in a new file once its log is long. The first record of the new file is then
// a carry record: what the gate had read from all the files before it. The gate takes its state
// from that record and replays the rest of the file as before. A carry record anywhere else in a
// log is refused like any record that is not the gate's.
const HEX64 = /^[0-9a-f]{64}$/;
const OPEN = ['waiting', 'allowed', 'started'];
const ENDED = ['denied', 'done', 'failed'];
const ROW = 'approvals,checked,data,id,rule,status,what,when,who';
const BAD_CARRY = 'carry record is not well formed';

export const isId = (x: unknown): x is string => typeof x === 'string' && HEX64.test(x);
const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const isName = (x: unknown): x is string => typeof x === 'string' && x.length > 0;

/** What a carry record of the second form holds of the gate's state. The keeper adds fields of its own. */
export interface CarryState { open: RequestInfo[]; finished: Record<string, Record<string, string[]>> }
/** (26 Dec 2026) What a carry record of the third form says of a request that ended in the file before:
 *  id, who, rule and how, and where it has them the key, the machine and the slip it was asked with. */
export interface EndedRow { id: string; who: string; rule: string; how: Status; key?: string; machine?: string; slip?: string }
export type Carried = { open: RequestInfo[] } & Record<string, unknown>;
const ENDED_ROW = ['id', 'who', 'rule', 'how'];
const ENDED_MORE = ['key', 'machine', 'slip'];

/** The detail of the carry record a log starts with, or null when it starts with none. */
export function carried(log: Chain): Carried | null {
  if (!Array.isArray(log) || log.length === 0 || !isObject(log[0])) return null;
  const entry = (log[0] as { entry?: unknown }).entry;
  const detail = isObject(entry) ? entry.detail : null;
  return isObject(detail) && detail.kind === 'carry' ? (detail as Carried) : null;
}

/** Whether this carry record is of the second form, which names every finished request of all the files
 *  before it. One of the third form (26 Dec 2026) names those that ended in the file before. */
export const namesAll = (carry: Record<string, unknown>): boolean => Object.prototype.hasOwnProperty.call(carry, 'finished');

/** Whether `ended`, of a carry record of the third form, is well formed. */
export const endedOk = (ended: unknown): ended is EndedRow[] => Array.isArray(ended) && ended.every((row) => {
  if (!isObject(row)) return false;
  const names = Object.keys(row);
  return ENDED_ROW.every((name) => names.includes(name)) && names.every((name) => typeof row[name] === 'string' && (ENDED_ROW.includes(name) || ENDED_MORE.includes(name)))
    && isId(row.id) && isName(row.who) && isName(row.rule) && ENDED.includes(row.how as string) && (row.slip === undefined || isId(row.slip));
});

/** Take the state from a carry record. Returns the reason it is refused, or ''.
 *  `open` holds every request that is waiting, allowed or started, in full, oldest first.
 *  `ended` holds those that ended in the file before, in the order `requests` gives them; of a
 *  finished request the gate reads only its rule and that it is finished. The second form has
 *  `finished` in its place: by rule and by how it ended, the ids of all of them in text order.
 *  known: the caller has checked this record, so its finished requests are not looked at one by one. */
function seed(state: State, r: DecisionRecord, rules: Rules, known: boolean): string {
  const d = r.detail as Record<string, unknown>;
  const rows = d.open, all = namesAll(d), ended = all ? d.finished : d.ended;
  if (r.who !== 'keeper' || r.what !== 'carry' || r.rule !== 'carry' || !Array.isArray(rows)
    || !(all ? isObject(ended) && !Object.prototype.hasOwnProperty.call(d, 'ended') : known || endedOk(ended))) return BAD_CARRY;
  for (const row of rows) {
    if (!isObject(row) || Object.keys(row).filter((k) => k !== 'stamp' && k !== 'until').sort().join() !== ROW || !isId(row.id) || state.has(row.id)) return BAD_CARRY;
    if (!isName(row.who) || !isName(row.what) || !isName(row.rule) || !isWhen(row.when)) return BAD_CARRY;
    const names = row.approvals;
    if (typeof row.status !== 'string' || !OPEN.includes(row.status) || !Array.isArray(names) || !names.every(isName)
      || new Set(names).size !== names.length || !(row.checked === null || typeof row.checked === 'boolean')) return BAD_CARRY;
    const ends: unknown = Object.prototype.hasOwnProperty.call(row, 'until') ? row.until : names.map(() => null); // the end of each approval, or null, in the order of `approvals` (27 Dec 2026)
    if (!Array.isArray(ends) || ends.length !== names.length || !ends.every((end) => end === null || isWhen(end))
      || (Object.prototype.hasOwnProperty.call(row, 'until') && ends.every((end) => end === null))) return BAD_CARRY;
    // An open request keeps the stamp of its rule across a roll-over (24 Dec 2026), and is
    // held to it as on the day it was asked: the carried request is judged by the same rule.
    const rule = has(rules, row.rule) && wellFormed(rules[row.rule]) ? rules[row.rule] : null;
    if (Object.prototype.hasOwnProperty.call(row, 'stamp')) {
      if (row.stamp === null || row.stamp === undefined) return BAD_CARRY;
      if (rule === null || row.stamp !== ruleStamp(rule)) return 'rule does not match its stamp';
    // (25 Dec 2026) Its rule is asked the same as on that day, too: in a single file the request
    // itself is refused under a rule that cannot be read, and here only its approval came by.
    // (27 Dec 2026) And one whose rule is no longer there is refused as there, or what was
    // approved under a rule could still start after the rule was taken away.
    } else if (!has(rules, row.rule)) return 'unknown rule';
    else if (rule === null) return 'rule is not well formed';
    else if (rule !== null && rule.stamped === true) return 'no rule stamp';
    state.set(row.id, { who: row.who, rule: row.rule, status: row.status as Status, approved: [...names], checked: row.checked,
      until: [...ends] });
  }
  if (!all) {
    for (const row of ended as EndedRow[]) {
      if (state.has(row.id)) return BAD_CARRY;
      state.set(row.id, { who: null, rule: row.rule, status: row.how, approved: [], checked: null, until: [] });
    }
    return '';
  }
  for (const [rule, by] of Object.entries(ended as Record<string, unknown>)) {
    if (!rule || !isObject(by) || Object.keys(by).length === 0) return BAD_CARRY;
    for (const [how, ids] of Object.entries(by)) {
      if (known) {
        const row: Req = { who: null, rule, status: how as Status, approved: [], checked: null, until: [] }; // one for all: nothing changes a finished request
        for (const id of ids as string[]) state.set(id, row);
        continue;
      }
      if (!ENDED.includes(how) || !Array.isArray(ids) || ids.length === 0) return BAD_CARRY;
      let last = '';
      for (const id of ids) {
        if (!isId(id) || id <= last || state.has(id)) return BAD_CARRY;
        state.set(id, { who: null, rule, status: how as Status, approved: [], checked: null, until: [] });
        last = id;
      }
    }
  }
  return '';
}

/** What a carry record of the second form, written after this log, holds of the gate's state:
 *  { open, finished }. No keeper writes that form since 26 Dec 2026; the logs that have it are checked.
 *  It is a function of the rules and the log alone, so whoever checks a log in several files
 *  computes it again from the file before and compares. The log may itself start with a carry, of
 *  this form: one of the third form does not name every finished request, and is refused here.
 *  rows: what `requests` gives for this very log, from a caller that has it: the log is then not checked again. */
export function carryState(rules: Rules, log: Chain, rows: RequestInfo[] = requests(rules, log)): CarryState {
  const before = carried(log);
  if (before !== null && !namesAll(before)) throw new Error('gate: the carry record this log starts with does not name every finished request');
  // Kept in the order the names first came, as the Python gate keeps them: the files are the same.
  const ended = new Map<string, Map<string, string[]>>();
  for (const [rule, by] of Object.entries((before?.finished ?? {}) as CarryState['finished'])) {
    ended.set(rule, new Map(Object.entries(by).map(([how, ids]) => [how, [...ids]])));
  }
  for (const row of rows) {
    if (!ENDED.includes(row.status)) continue;
    if (!ended.has(row.rule)) ended.set(row.rule, new Map());
    const by = ended.get(row.rule)!;
    if (!by.has(row.status)) by.set(row.status, []);
    by.get(row.status)!.push(row.id);
  }
  const finished = Object.fromEntries([...ended].map(([rule, by]) => [rule, Object.fromEntries([...by].map(([how, ids]) => [how, ids.sort()]))]));
  return { open: rows.filter((row) => OPEN.includes(row.status)), finished };
}

function replay(rules: Rules, log: Chain, known: number): { state: State; at: number; reason: string } {
  const state: State = new Map();
  for (let at = 0; at < log.length; at++) {
    if (at === 0 && carried(log) !== null) {
      const refused = seed(state, log[0].entry as DecisionRecord, rules, known > 0);
      if (refused) return { state, at: 0, reason: refused };
      continue;
    }
    const reason = step(rules, state, log[at].entry as DecisionRecord, log[at].seal, log[at].prev);
    if (reason) return { state, at, reason };
  }
  return { state, at: log.length, reason: '' };
}

/** The log checked and replayed, once: the state, and the first entry that should not be there. */
function judge(rules: Rules, log: Chain, known = 0): { state: State; verdict: Audit } {
  const c: Check = check(log, known);
  if (!c.ok) return { state: new Map(), verdict: c };
  const { state, at, reason } = replay(rules, log, known);
  return { state, verdict: reason ? { ok: false, at, reason } : { ok: true, at: -1, reason: '' } };
}

/** Replay the whole log against the rules: the first entry that should not be there. */
export const audit = (rules: Rules, log: Chain): Audit => judge(rules, log).verdict;

function stateOf(rules: Rules, log: Chain, known = 0): State {
  const { state, verdict } = judge(rules, log, known);
  if (!verdict.ok) throw new Error('gate: the log does not check out');
  return state;
}

/** Add one record, if the rules let it. state: that of this same log. */
function put(rules: Rules, log: Chain, state: State, r: DecisionRecord): Chain {
  const reason = step(rules, state, r, '', head(log));
  if (reason) throw new Error('gate: ' + reason);
  return add(log, r);
}

/** Ask to do something under a rule. The id of the request is the head of the log returned.
 *  sig: the asker's signature of requestMessage(head of the log, who, what, rule, when, data),
 *  when the rule lists askers; under a stamped rule, of that message with stampFor(rules, rule).
 *  Under a stamped rule the request carries the stamp of the rule; the gate puts it there. */
export const request = (rules: Rules, log: Chain, who: string, what: string, rule: string, when: string, data: unknown = null, sig?: string | null): Chain => {
  const stamp = stampFor(rules, rule);
  const r = make(who, what, rule, when, { kind: 'request', data, ...(stamp === null ? {} : { stamp }), ...(sig === undefined || sig === null ? {} : { sig }) });
  return put(rules, log, stateOf(rules, log), r);
};

/** The state of the log, and the request with this id in it. */
function find(rules: Rules, log: Chain, id: string): { state: State; q: Req } {
  const state = stateOf(rules, log), q = state.get(id);
  if (!q) throw new Error('gate: no such request');
  return { state, q };
}

function answer(rules: Rules, log: Chain, who: string, id: string, when: string, what: string, detail: Record<string, unknown>, sig?: string): Chain {
  const { state, q } = find(rules, log, id);
  return put(rules, log, state, make(who, what, q.rule, when, sig === undefined ? detail : { ...detail, sig }));
}

/** Record that who ran the request's check and whether it passed, with what they saw.
 *  sig: the checker's signature of checkMessage(...), when the rule lists keys. */
export function checked(rules: Rules, log: Chain, who: string, id: string, when: string, passed: boolean, evidence: unknown = null, sig?: string): Chain {
  return answer(rules, log, who, id, when, 'check', { kind: 'check', ref: id, passed, evidence }, sig);
}

/** sig: the approver's signature of approvalMessage('approval', id, who, when, until), when the rule lists keys.
 *  until: the last time at which the approval is good. After it the request waits again; without it the approval has no end. */
export const approve = (rules: Rules, log: Chain, who: string, id: string, when: string, sig?: string, until?: string): Chain =>
  answer(rules, log, who, id, when, 'approve', { kind: 'approval', ref: id, ...(until === undefined ? {} : { until }) }, sig);
/** A no. Final, and good until the action starts: it also takes back a yes (27 Dec 2026). */
export const deny = (rules: Rules, log: Chain, who: string, id: string, when: string, sig?: string): Chain => answer(rules, log, who, id, when, 'deny', { kind: 'denial', ref: id }, sig);

function own(rules: Rules, log: Chain, id: string, when: string, what: string, detail: Record<string, unknown>): Chain {
  const { state, q } = find(rules, log, id);
  // A request that finished in an older file: the gate takes from the carry record its rule and how
  // it ended, not who asked. It is refused as it would be with the whole history in one file.
  if (q.who === null) throw new Error('gate: ' + (detail.kind === 'failure' ? 'not started' : 'not allowed'));
  return put(rules, log, state, make(q.who, what, q.rule, when, detail));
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

export interface RequestInfo { id: string; who: string; what: string; rule: string; when: string; data: unknown; status: Status; approvals: string[]; checked: boolean | null; stamp?: unknown; until?: (string | null)[] }

/** Every request in the log, oldest first, with where it stands and who has approved it.
 *  A log that starts with a carry record gives the open requests it carries first; the requests
 *  that finished in older files are not in it (the keeper's `requests` reads those files).
 *  A request that carries the stamp of its rule has it here too, as `stamp`, and one with approvals
 *  that have an end has those as `until`, a list in the order of `approvals`, null for one without an end.
 *  at: a time. Given: where each stands then, so an approval whose end is before it no longer counts.
 *  Without it: where each stood at the last record about it.
 *  known: 1 when the log starts with a carry record the caller has worked out itself, from the file
 *  before it: that record is then taken as it is. Every other record is checked, as always. */
export function requests(rules: Rules, log: Chain, known = 0, at: string | null = null): RequestInfo[] {
  const state = stateOf(rules, log, known);
  const out: RequestInfo[] = [];
  const standing = (id: string): Pick<RequestInfo, 'status' | 'approvals' | 'checked' | 'until'> => {
    const q = state.get(id)!;
    if (at !== null) lapse(rules, q, at);
    return { status: q.status, approvals: [...q.approved], checked: q.checked, ...(q.until.some((end) => end !== null) ? { until: [...q.until] } : {}) };
  };
  for (const row of carried(log)?.open ?? []) {
    out.push({ id: row.id, who: row.who, what: row.what, rule: row.rule, when: row.when, data: row.data, ...standing(row.id),
      ...(Object.prototype.hasOwnProperty.call(row, 'stamp') ? { stamp: row.stamp } : {}) });
  }
  for (const link of log) {
    const e = link.entry as DecisionRecord;
    const d = e.detail as { kind?: unknown; data?: unknown; stamp?: unknown } | null;
    if (typeof d === 'object' && d !== null && d.kind === 'request') {
      out.push({ id: link.seal, who: e.who, what: e.what, rule: e.rule, when: e.when, data: d.data ?? null, ...standing(link.seal),
        ...(d.stamp !== undefined && d.stamp !== null ? { stamp: d.stamp } : {}) });
    }
  }
  return out;
}

export default { request, approve, deny, checked, start, done, fail, status, audit, approvals, requests, approvalMessage, checkMessage, requestMessage, ruleStamp, stampFor, carried, carryState, namesAll, endedOk };
