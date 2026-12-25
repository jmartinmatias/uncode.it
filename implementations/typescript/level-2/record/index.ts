/**
 * record — Level 2 Primitive
 *
 * A decision record, kept in a level 1 chain: who did what, under which rule, and when.
 * Only well-formed records get in, and time never goes backwards
 * (specs/level-2/record/SPEC.md; proofs in proofs/lean/Uncode/Level2.lean).
 */
import { hash } from '../../level-0/hash/index';
import { MAX_DEPTH, tooDeep, validValue } from '../../level-0/valid-text/index';
import { Chain, GENESIS, append, entries, firstBroken, head } from '../../level-1/chain/index';

export interface DecisionRecord {
  readonly who: string;
  readonly what: string;
  readonly rule: string;
  readonly when: string;
  readonly detail: unknown;
}
export interface Check { ok: boolean; at: number; reason: '' | 'broken link' | 'not a record' | 'time goes backwards' }
/** `records` is there only when the log holds entries that are not records: how many are records. */
export interface Receipt { count: number; head: string; from: string | null; to: string | null; records?: number }

export const FIELDS = ['detail', 'rule', 'what', 'when', 'who'];
const WHEN = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$/;
const isText = (x: unknown): x is string => typeof x === 'string' && x.length > 0;

/** UTC time as text in one fixed shape, 2026-11-22T10:00:00Z, so that text order is time order. */
export const isWhen = (x: unknown): x is string => typeof x === 'string' && WHEN.test(x);

/** False when x is, or holds anywhere inside it (a list item, an object's key or value), text with a lone
 * surrogate: half of a pair, which is not a character. (6 Dec 2026: such text was let in. Level 0 hash
 * reads every lone surrogate as U+FFFD, so two different texts sealed alike and one could be swapped for
 * the other unseen, and Go's JSON reader rewrites it, so one log got two verdicts. hash keeps that rule to
 * go on checking old logs; a new record may not hold such text. 7 Dec 2026: the check is the level 0 brick
 * valid-text.) */
const validUnicode: (x: unknown, limit?: number) => boolean = validValue;

/** How many lists and objects may lie one inside the other in the detail of a record. A record is sealed as
 * [the seal before it, the record], and the record holds its detail: two levels around it, and level 0 hash
 * takes MAX_DEPTH in all. (7 Dec 2026: there was no such rule. Go looked 1000 levels down and let text that
 * is not valid through below that; Python stopped with a bare RecursionError on detail about 490 levels
 * deep; Go's process died on detail that holds itself.) */
export const MAX_DETAIL_DEPTH = MAX_DEPTH - 2;
export const TOO_DEEP = `record: detail nested deeper than ${MAX_DETAIL_DEPTH} lists and objects cannot be recorded`;

function hasShape(x: unknown): x is DecisionRecord {
  if (typeof x !== 'object' || x === null || Array.isArray(x)) return false;
  const r = x as Record<string, unknown>;
  return Object.keys(r).sort().join() === FIELDS.join() && isText(r.who) && isText(r.what) && isText(r.rule) && isWhen(r.when);
}

export function isRecord(x: unknown): x is DecisionRecord {
  // the record is one object around its detail, so the detail gets MAX_DETAIL_DEPTH
  return hasShape(x) && validUnicode(x, MAX_DETAIL_DEPTH + 1);
}

export function make(who: string, what: string, rule: string, when: string, detail: unknown = null): DecisionRecord {
  const r = { who, what, rule, when, detail };
  if (!hasShape(r)) throw new Error('record: who, what and rule must be text, when must look like 2026-11-22T10:00:00Z');
  if (tooDeep(detail, MAX_DETAIL_DEPTH)) throw new Error(TOO_DEEP);
  if (!validUnicode(r)) throw new Error('record: text that is not valid Unicode (a lone surrogate) cannot be recorded');
  return r;
}

/** The entries of the log that are records. A log made only with add holds nothing else; one put together
 * through the chain directly may (29 Nov 2026: TypeScript read a time out of whatever was there, Python
 * crashed, Go and Rust used none; now all take its records only). */
const records = (log: Chain): DecisionRecord[] => entries(log).filter(isRecord);
/** The time of the last record in the log, '' when it has none: a record is never dated before it. Found by
 * walking back from the end and stopping at the first record. (6 Dec 2026: since 29 Nov every add put the
 * whole log through isRecord to find it, so building a log took time that grew with the square of its
 * length: 8000 adds took 14 seconds.) */
const lastWhen = (log: Chain): string => {
  for (let i = log.length - 1; i >= 0; i--) {
    const link = log[i];
    const entry = link && typeof link === 'object' ? link.entry : undefined;
    if (isRecord(entry)) return entry.when;
  }
  return '';
};

/** A new log with the record on the end. Refused: not a record, or dated before the last one. */
export function add(log: Chain, r: unknown): Chain {
  if (!isRecord(r)) throw new Error('record: not a record');
  if (r.when < lastWhen(log)) throw new Error('record: time goes backwards');
  return append(log, { ...r });
}

/** The first problem, or ok. known: how many links at the start the caller has checked already; they are
 * not checked again. */
export function check(log: Chain, known = 0): Check {
  const broken = firstBroken(log, known);
  let at = known, last = known > 0 ? (log[known - 1].entry as DecisionRecord).when : '', reason: Check['reason'] = '';
  for (const link of known > 0 ? log.slice(known) : log) {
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
  return records(log).filter((e) => field in e && hash((e as unknown as Record<string, unknown>)[field]) === want);
}

/** What to hand to a third party: how many entries, from when to when, and the head. When the log holds
 * entries that are not records, `records` says how many are (6 Dec 2026: the receipt gave no sign of them;
 * a log of records only has no such field, so its receipt hashes as before). */
export const receipt = (log: Chain): Receipt => {
  const rs = records(log);
  const out: Receipt = { count: log.length, head: log.length ? head(log) : GENESIS,
    from: rs.length ? rs[0].when : null, to: rs.length ? rs[rs.length - 1].when : null };
  if (rs.length !== log.length) out.records = rs.length;
  return out;
};

export default { FIELDS, MAX_DETAIL_DEPTH, isWhen, isRecord, make, add, check, by, receipt };
