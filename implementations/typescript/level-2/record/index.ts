/**
 * record — Level 2 Primitive
 *
 * A decision record, kept in a level 1 chain: who did what, under which rule, and when.
 * Only well-formed records get in, and time never goes backwards
 * (specs/level-2/record/SPEC.md; proofs in proofs/lean/Uncode/Level2.lean).
 */
import { hash } from '../../level-0/hash/index';
import { Chain, GENESIS, append, entries, firstBroken, head } from '../../level-1/chain/index';

export interface DecisionRecord {
  readonly who: string;
  readonly what: string;
  readonly rule: string;
  readonly when: string;
  readonly detail: unknown;
}
export interface Check { ok: boolean; at: number; reason: '' | 'broken link' | 'not a record' | 'time goes backwards' }
export interface Receipt { count: number; head: string; from: string | null; to: string | null }

export const FIELDS = ['detail', 'rule', 'what', 'when', 'who'];
const WHEN = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/;
const isText = (x: unknown): x is string => typeof x === 'string' && x.length > 0;

/** UTC time as text in one fixed shape, 2026-11-22T10:00:00Z, so that text order is time order. */
export const isWhen = (x: unknown): x is string => typeof x === 'string' && WHEN.test(x);

export function isRecord(x: unknown): x is DecisionRecord {
  if (typeof x !== 'object' || x === null || Array.isArray(x)) return false;
  const r = x as Record<string, unknown>;
  return Object.keys(r).sort().join() === FIELDS.join() && isText(r.who) && isText(r.what) && isText(r.rule) && isWhen(r.when);
}

export function make(who: string, what: string, rule: string, when: string, detail: unknown = null): DecisionRecord {
  const r = { who, what, rule, when, detail };
  if (!isRecord(r)) throw new Error('record: who, what and rule must be text, when must look like 2026-11-22T10:00:00Z');
  return r;
}

const lastWhen = (log: Chain): string => (log.length ? (log[log.length - 1].entry as DecisionRecord).when : '');

/** A new log with the record on the end. Refused: not a record, or dated before the last one. */
export function add(log: Chain, r: unknown): Chain {
  if (!isRecord(r)) throw new Error('record: not a record');
  if (r.when < lastWhen(log)) throw new Error('record: time goes backwards');
  return append(log, { ...r });
}

/** The first problem, or ok. */
export function check(log: Chain): Check {
  const broken = firstBroken(log);
  let at = 0, last = '', reason: Check['reason'] = '';
  for (const link of log) {
    const entry = link && typeof link === 'object' ? link.entry : undefined;
    if (!isRecord(entry)) reason = 'not a record';
    else if (entry.when < last) reason = 'time goes backwards';
    if (reason) break;
    at++; last = (entry as DecisionRecord).when;
  }
  if (broken >= 0 && (!reason || broken <= at)) return { ok: false, at: broken, reason: 'broken link' };
  if (reason) return { ok: false, at, reason };
  return { ok: true, at: -1, reason: '' };
}

/** The records whose field has this content (compared as level 0 hash does). */
export function by(log: Chain, field: string, value: unknown): DecisionRecord[] {
  const want = hash(value);
  return entries(log).filter((e): e is DecisionRecord =>
    typeof e === 'object' && e !== null && field in e && hash((e as Record<string, unknown>)[field]) === want);
}

/** What to hand to a third party: how many records, from when to when, and the head. */
export const receipt = (log: Chain): Receipt => ({
  count: log.length, head: log.length ? head(log) : GENESIS,
  from: log.length ? (log[0].entry as DecisionRecord).when : null, to: log.length ? lastWhen(log) : null,
});

export default { FIELDS, isWhen, isRecord, make, add, check, by, receipt };
