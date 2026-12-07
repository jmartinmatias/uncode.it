// The TypeScript bricks on the cases of scripts/pure_diff.py: one case per line in, one answer per line out.
// The forms and the vocabulary of functions are described in proofs/lean/diff/PureDiff.lean.
/* eslint-disable @typescript-eslint/no-explicit-any */
import { readFileSync } from 'node:fs';
import { identity } from '../../implementations/typescript/level-0/identity/index';
import { compose, composeRight, composeAll } from '../../implementations/typescript/level-0/compose/index';
import { constant } from '../../implementations/typescript/level-0/constant/index';
import { converge } from '../../implementations/typescript/level-0/converge/index';
import { apply, applyTo, applyLater } from '../../implementations/typescript/level-0/apply/index';
import { flip } from '../../implementations/typescript/level-0/flip/index';
import { curry } from '../../implementations/typescript/level-0/curry/index';
import { partial } from '../../implementations/typescript/level-0/partial/index';
import { not, notFn } from '../../implementations/typescript/level-0/not/index';
import { and, andFn, andAll } from '../../implementations/typescript/level-0/and/index';
import { or, orFn, orAll } from '../../implementations/typescript/level-0/or/index';
import { pair, first, second, mapPair } from '../../implementations/typescript/level-0/pair/index';
import { nothing, isNothing, withDefault } from '../../implementations/typescript/level-0/nothing/index';
import { noop } from '../../implementations/typescript/level-0/noop/index';
import { clone } from '../../implementations/typescript/level-0/clone/index';
import { isType, isNumber, isNothingType } from '../../implementations/typescript/level-0/is-type/index';
import { equals, deepEquals } from '../../implementations/typescript/level-0/equals/index';
import { compare, compareBy, reverseCompare } from '../../implementations/typescript/level-0/compare/index';
import { map } from '../../implementations/typescript/level-1/map/index';
import { filter } from '../../implementations/typescript/level-1/filter/index';
import { reduce } from '../../implementations/typescript/level-1/reduce/index';
import { pipe } from '../../implementations/typescript/level-1/pipe/index';
import { ifThen } from '../../implementations/typescript/level-1/if-then/index';
import { guard } from '../../implementations/typescript/level-1/guard/index';
import { select } from '../../implementations/typescript/level-1/select/index';
import { split } from '../../implementations/typescript/level-1/split/index';
import { merge } from '../../implementations/typescript/level-1/merge/index';
import { join } from '../../implementations/typescript/level-1/join/index';
import { iterateUntilReport } from '../../implementations/typescript/level-1/loop/index';
import { fallback } from '../../implementations/typescript/level-1/fallback/index';
import { tryCatch } from '../../implementations/typescript/level-1/try-catch/index';
import { tap } from '../../implementations/typescript/level-1/tap/index';
import { memo } from '../../implementations/typescript/level-1/memo/index';
import * as R from '../../implementations/typescript/level-2/result/index';
import * as O from '../../implementations/typescript/level-2/option/index';
import * as FL from '../../implementations/typescript/level-2/list/index';
import { iterator, toArray as iterToArray } from '../../implementations/typescript/level-2/iterator/index';
import * as LN from '../../implementations/typescript/level-2/lens/index';
import { matcher, MatchError } from '../../implementations/typescript/level-2/matcher/index';
import { transformer } from '../../implementations/typescript/level-2/transformer/index';
import * as V from '../../implementations/typescript/level-2/validator/index';
import { batch, batchBy } from '../../implementations/typescript/level-2/batch/index';

class Failed extends Error {}
/** What a level gives for a form it has no call for. */
const MISSING = Symbol('missing');

const int = (s: string): number => Number(s);
function unary(s: string): (x: number) => number {
  const [name, k] = s.split(':');
  const n = Number(k);
  if (name === 'id') return (x) => x;
  if (name === 'neg') return (x) => 0 - x;
  if (name === 'add') return (x) => x + n;
  if (name === 'mul') return (x) => (x * n === 0 ? 0 : x * n);
  if (name === 'const') return () => n;
  throw new Error('no such function ' + s);
}
function test(s: string): (x: number) => boolean {
  const [name, k] = s.split(':');
  const n = Number(k);
  if (name === 'even') return (x) => x % 2 === 0;
  if (name === 'lt') return (x) => x < n;
  if (name === 'gt') return (x) => x > n;
  if (name === 'eq') return (x) => x === n;
  if (name === 'always') return () => true;
  if (name === 'never') return () => false;
  throw new Error('no such test ' + s);
}
function binary(s: string): (a: number, b: number) => number {
  if (s === 'add2') return (a, b) => a + b;
  if (s === 'sub2') return (a, b) => a - b;
  if (s === 'mul2') return (a, b) => (a * b === 0 ? 0 : a * b);
  if (s === 'fst2') return (a, _b) => a;
  if (s === 'snd2') return (_a, b) => b;
  throw new Error('no such function ' + s);
}
function failing(s: string): (x: number) => number {
  const i = s.indexOf(':');
  const name = s.slice(0, i);
  const rest = s.slice(i + 1);
  if (name === 'ok') return unary(rest);
  if (name === 'failon') return (x) => { if (x === Number(rest)) throw new Failed('e' + rest); return x; };
  if (name === 'fail') return () => { throw new Failed('e' + rest); };
  throw new Error('no such function ' + s);
}

function show(v: any): string {
  if (v === undefined || v === null) return 'none';
  if (Array.isArray(v)) return '[' + v.map(show).join(' ') + ']';
  if (typeof v === 'number' && Object.is(v, -0)) return '0';
  return String(v);
}
/** A list at the head of the words (its length, then its elements) and what is left. */
function takeList(w: string[]): [string[], string[]] {
  const n = Number(w[0]);
  return [w.slice(1, 1 + n), w.slice(1 + n)];
}
/** The value at the head of the words; `nil` is what N stands for. */
function readValue(w: string[], nil: unknown): [any, string[]] {
  const head = w[0];
  let rest = w.slice(1);
  if (head === 'N') return [nil, rest];
  if (head === 'nan') return [NaN, rest];
  if (head === 'fn') return [(x: unknown) => x, rest];
  if (head === 'T') return [true, rest];
  if (head === 'F') return [false, rest];
  if (head === 'P') {
    const [a, r1] = readValue(rest, nil);
    const [b, r2] = readValue(r1, nil);
    return [pair(a, b), r2];
  }
  if (head[0] === 'i') return [Number(head.slice(1)), rest];
  if (head[0] === 's') return [head.slice(1), rest];
  const n = Number(head.slice(1));
  const items: any[] = [];
  const fields: Record<string, unknown> = {};
  for (let i = 0; i < n; i++) {
    let key = '';
    if (head[0] === 'O') { key = rest[0]; rest = rest.slice(1); }
    const [v, r] = readValue(rest, nil);
    rest = r;
    if (head[0] === 'O') fields[key] = v; else items.push(v);
  }
  return [head[0] === 'O' ? fields : items, rest];
}
const num = (s: string): number => (s === 'nan' ? NaN : Number(s));
const opt = (s: string): any => (s === 'none' ? nothing : Number(s));
const bool = (s: string): boolean => s === 'true';

function level0(b: string, form: string, w: string[]): any {
  const key = b + ' ' + form;
  switch (key) {
    case 'identity identity': return identity(int(w[0]));
    case 'compose compose': return compose(unary(w[0]), unary(w[1]))(int(w[2]));
    case 'compose right': return composeRight(unary(w[0]), unary(w[1]))(int(w[2]));
    case 'compose all': { const [fs, r] = takeList(w); return (composeAll as any)(...fs.map(unary))(int(r[0])); }
    case 'constant constant': return constant(int(w[0]))(int(w[1]));
    case 'converge converge': return converge(binary(w[0]), unary(w[1]), unary(w[2]))(int(w[3]));
    case 'apply apply': return apply(unary(w[0]), int(w[1]));
    case 'apply to': return applyTo(int(w[0]))(unary(w[1]));
    case 'apply later': return applyLater(unary(w[0]), int(w[1]))();
    case 'flip flip': return flip(binary(w[0]))(int(w[1]), int(w[2]));
    case 'curry curry': return curry(binary(w[0]))(int(w[1]))(int(w[2]));
    case 'partial partial': return (partial as any)(binary(w[0]), int(w[1]))(int(w[2]));
    case 'not not': return not(bool(w[0]));
    case 'not fn': return notFn(test(w[0]))(int(w[1]));
    case 'and and': return and(bool(w[0]), bool(w[1]));
    case 'and fn': return andFn(test(w[0]), test(w[1]))(int(w[2]));
    case 'and all': { const [ps, r] = takeList(w); return andAll(...ps.map(test))(int(r[0])); }
    case 'or or': return or(bool(w[0]), bool(w[1]));
    case 'or fn': return orFn(test(w[0]), test(w[1]))(int(w[2]));
    case 'or all': { const [ps, r] = takeList(w); return orAll(...ps.map(test))(int(r[0])); }
    case 'pair pair': { const p = pair(int(w[0]), int(w[1])); return [first(p), second(p)]; }
    case 'pair map': { const p = mapPair(unary(w[0]), unary(w[1]), pair(int(w[2]), int(w[3]))); return [first(p), second(p)]; }
    case 'nothing is': return isNothing(opt(w[0]));
    case 'nothing default': return withDefault(opt(w[0]), int(w[1]));
    case 'noop noop': { const r: unknown = (noop as any)(int(w[0])); return r === undefined ? 'unit' : r; }
    case 'clone clone': { const xs = takeList(w)[0].map(int); const c = clone(xs); xs.push(99); return c; }
    case 'is-type type': return isType(readValue(w, nothing)[0]);
    case 'is-type number': return isNumber(readValue(w, nothing)[0]);
    case 'is-type nothing': return isNothingType(readValue(w, nothing)[0]);
    case 'equals equals': return equals(num(w[0]), num(w[1]));
    case 'equals deep': { const [a, r] = readValue(w, null); return deepEquals(a, readValue(r, null)[0]); }
    case 'compare compare': return compare(num(w[0]), num(w[1]));
    case 'compare by': return compareBy(unary(w[0]))(int(w[1]), int(w[2]));
    case 'compare reverse': return reverseCompare(compare as any)(num(w[0]), num(w[1]));
    default: return MISSING;
  }
}

/** `ok:<answer>` or, when a function of the vocabulary failed, `err:<its text>`. */
function outcome(thunk: () => any): string {
  try {
    return 'ok:' + show(thunk());
  } catch (err) {
    if (err instanceof Failed) return 'err:' + err.message;
    throw err;
  }
}
/** A record as `[key:value ...]`, keys rising; a list as `[a b]`; a number as it is. */
function showData(v: any): string {
  if (Array.isArray(v)) return '[' + v.map(showData).join(' ') + ']';
  if (v !== null && typeof v === 'object') return '[' + Object.keys(v).sort().map((k) => k + ':' + showData(v[k])).join(' ') + ']';
  return show(v);
}
function takePairs(w: string[]): [[string, string][], string[]] {
  const n = Number(w[0]);
  const pairs: [string, string][] = [];
  for (let i = 0; i < n; i++) pairs.push([w[1 + 2 * i], w[2 + 2 * i]]);
  return [pairs, w.slice(1 + 2 * n)];
}
function handler(s: string): (err: unknown, x: number) => number {
  const [name, k] = s.split(':');
  const text = (err: unknown): string => (err instanceof Error ? err.message : String(err));
  if (name === 'recover') return () => Number(k);
  if (name === 'len') return (err) => text(err).length;
  return (err) => { throw new Failed('w' + text(err)); };
}
const joiners: Record<string, (...xs: number[]) => number> = {
  sum: (...xs) => xs.reduce((a, b) => a + b, 0),
  count: (...xs) => xs.length,
  last: (...xs) => (xs.length ? xs[xs.length - 1] : 0),
};
function firstTime(): (x: number) => boolean {
  const seen: number[] = [];
  return (x) => { const fresh = !seen.includes(x); seen.push(x); return fresh; };
}

function level1(b: string, form: string, w: string[]): any {
  switch (b + ' ' + form) {
    case 'map map': return map(unary(w[0]))(takeList(w.slice(1))[0].map(int));
    case 'filter filter': return filter(test(w[0]))(takeList(w.slice(1))[0].map(int));
    case 'filter noting': return filter(firstTime())(takeList(w)[0].map(int));
    case 'reduce reduce': return reduce(binary(w[0]), int(w[1]))(takeList(w.slice(2))[0].map(int));
    case 'reduce nostart':
      try { return reduce(binary(w[0]))(takeList(w.slice(1))[0].map(int)); } catch (err) { if (err instanceof TypeError) return null; throw err; }
    case 'pipe pipe': { const [fs, r] = takeList(w); return pipe(...fs.map(unary))(int(r[0])); }
    case 'pipe failing': { const [fs, r] = takeList(w); return outcome(() => pipe(...fs.map(failing))(int(r[0]))); }
    case 'if-then ifThen': return ifThen(test(w[0]), unary(w[1]), unary(w[2]))(int(w[3]));
    case 'if-then only': return ifThen(test(w[0]), unary(w[1]))(int(w[2]));
    case 'guard guard': {
      const [conds, r] = takePairs(w);
      const res = guard(conds.map(([p, m]) => ({ check: test(p), message: m })))(int(r[0]));
      return res.ok ? 'ok:' + show(res.value) : 'err:' + show(res.errors);
    }
    case 'select select': {
      const [cs, r] = takePairs(w);
      const cases = cs.map(([p, f]) => ({ when: test(p), then: unary(f) }));
      return r[0] === 'none' ? select(cases)(int(r[1])) : select(cases, unary(r[0]))(int(r[1]));
    }
    case 'split split': { const [fs, r] = takeList(w); return split(...fs.map(unary))(int(r[0])); }
    case 'split failing': { const [fs, r] = takeList(w); return outcome(() => split(...fs.map(failing))(int(r[0]))); }
    case 'merge flat': case 'merge deep': case 'merge lists': {
      const [a, r] = readValue(w, null);
      return showData(merge(a, readValue(r, null)[0]));
    }
    case 'join join': return join(joiners[w[0]])(takeList(w.slice(1))[0].map(int));
    case 'loop iterate': {
      const r = iterateUntilReport(unary(w[0]), test(w[1]), int(w[2]))(int(w[3]));
      return `${show(r.state)} ${show(r.done)} ${show(r.steps)}`;
    }
    case 'fallback fallback': { const [fs, r] = takeList(w); return outcome(() => fallback(...fs.map(failing))(int(r[0]))); }
    case 'try-catch tryCatch': return outcome(() => tryCatch(failing(w[0]), handler(w[1]))(int(w[2])));
    case 'tap tap': {
      const log: string[] = [];
      const r = tap((v: number) => { log.push('s' + v); return 99; })(int(w[0]));
      return `${show(r)} ${show(log)}`;
    }
    case 'memo memo': {
      let calls = 0;
      const f = unary(w[0]);
      const m = memo((x: number) => { calls++; return f(x); });
      return `${show(takeList(w.slice(1))[0].map((x) => m(int(x))))} ${calls}`;
    }
    default: return MISSING;
  }
}

const res = (s: string): R.Result<number, string> => (s.startsWith('ok:') ? R.ok(Number(s.slice(3))) : R.err(s.slice(4)));
const showRes = (r: R.Result<any, any>): string => (R.isOk(r) ? 'ok:' + show(r.value) : 'err:' + String(r.error));
/** What a function of the vocabulary gave, as a result. */
function resOf(thunk: () => number): R.Result<number, string> {
  try {
    return R.ok(thunk());
  } catch (err) {
    if (err instanceof Failed) return R.err(err.message);
    throw err;
  }
}
const option = (s: string): O.Option<number> => (s === 'none' ? O.none() : O.some(Number(s)));
const showOpt = (o: O.Option<number>): string => show(O.toNullable(o));
type Two = [number, number];
const pairLens = (which: string): LN.Lens<Two, number> =>
  which === 'fst' ? LN.lens((s: Two) => s[0], (s: Two, a: number): Two => [a, s[1]]) : LN.lens((s: Two) => s[1], (s: Two, a: number): Two => [s[0], a]);
const outerLens: LN.Lens<[Two, number], Two> = LN.lens((s: [Two, number]) => s[0], (s: [Two, number], a: Two): [Two, number] => [a, s[1]]);
const showChecked = (r: V.ValidationResult<number>): string => (r.isOk() ? 'ok:' + show(r.getOrElse(0)) : 'err:' + show(r.getErrors()));
const rule = (p: string, m: string): V.Validator<number> => V.validator({ check: test(p), message: m });

function level2(b: string, form: string, w: string[]): any {
  switch (b + ' ' + form) {
    case 'result isOk': return R.isOk(res(w[0]));
    case 'result map': return showRes(R.map(res(w[0]), unary(w[1])));
    case 'result mapErr': return showRes(R.mapErr(res(w[0]), (e) => 'x' + e));
    case 'result flatMap': return showRes(R.flatMap(res(w[0]), (a) => resOf(() => failing(w[1])(a))));
    case 'result flatMapErr': return showRes(R.flatMapErr(res(w[0]), (e) => resOf(() => handler(w[1])(e, 0))));
    case 'result fold': return R.fold(res(w[0]), (e) => e.length, unary(w[1]));
    case 'result unwrapOr': return R.unwrapOr(res(w[0]), int(w[1]));
    case 'result all': return showRes(R.all(takeList(w)[0].map(res)));
    case 'option map': return showOpt(O.map(option(w[0]), unary(w[1])));
    case 'option flatMap': return showOpt(O.flatMap(option(w[0]), (x) => (test(w[1])(x) ? O.some(unary(w[2])(x)) : O.none())));
    case 'option filter': return showOpt(O.filter(option(w[0]), test(w[1])));
    case 'option unwrapOr': return O.unwrapOr(option(w[0]), int(w[1]));
    case 'option fold': return O.fold(option(w[0]), () => int(w[1]), unary(w[2]));
    case 'option equals': return O.equals(option(w[0]), option(w[1]));
    case 'option nullable': { const o = O.fromNullable(w[0] === 'none' ? null : int(w[0])); return `${O.isSome(o)} ${show(O.toNullable(o))}`; }
    case 'list append': { const [a, r] = takeList(w); return FL.toArray(FL.append(FL.fromArray(a.map(int)), FL.fromArray(takeList(r)[0].map(int)))); }
    case 'list reverse': return FL.toArray(FL.reverse(FL.fromArray(takeList(w)[0].map(int))));
    case 'list map': return FL.toArray(FL.map(FL.fromArray(takeList(w.slice(1))[0].map(int)), unary(w[0])));
    case 'list filter': return FL.toArray(FL.filter(FL.fromArray(takeList(w.slice(1))[0].map(int)), test(w[0])));
    case 'list fold': return FL.fold(FL.fromArray(takeList(w.slice(2))[0].map(int)), int(w[1]), binary(w[0]));
    case 'list length': return FL.length(FL.fromArray(takeList(w)[0].map(int)));
    case 'list equals': { const [a, r] = takeList(w); return FL.equals(FL.fromArray(a.map(int)), FL.fromArray(takeList(r)[0].map(int))); }
    case 'iterator walk': {
      const [xs, asks] = takeList(w);
      const it = iterator(xs.map(int));
      return asks.map((a) => {
        if (a === 'h') return show(it.hasNext());
        if (a === 'n') { try { return show(it.next()); } catch { return 'none'; } }
        if (a === 'r') { it.reset(); return 'r'; }
        return show(iterToArray(it));
      }).join(' ');
    }
    case 'lens get': return LN.get(pairLens(w[0]), [int(w[1]), int(w[2])]);
    case 'lens set': return LN.set(pairLens(w[0]), [int(w[2]), int(w[3])], int(w[1]));
    case 'lens modify': return LN.modify(pairLens(w[0]), [int(w[2]), int(w[3])], unary(w[1]));
    case 'lens compGet': return LN.get(LN.composeLens(outerLens, pairLens(w[0])), [[int(w[1]), int(w[2])], int(w[3])]);
    case 'lens compSet': {
      const whole: [Two, number] = [[int(w[2]), int(w[3])], int(w[4])];
      const r = LN.set(LN.composeLens(outerLens, pairLens(w[0])), whole, int(w[1]));
      return [r[0][0], r[0][1], r[1]];
    }
    case 'lens atGet': return LN.get(LN.index<number>(int(w[0])), takeList(w.slice(1))[0].map(int));
    case 'lens atSet': return LN.set(LN.index<number>(int(w[0])), takeList(w.slice(2))[0].map(int), int(w[1]));
    case 'matcher match': {
      const [cs, r] = takePairs(w);
      let m = matcher<number, number>();
      for (const [p, f] of cs) m = m.when(p.startsWith('v:') ? int(p.slice(2)) : test(p), unary(f));
      if (r[0] !== 'none') return m.otherwise(unary(r[0])).build()(int(r[1]));
      try { return m.build()(int(r[1])); } catch (err) { if (err instanceof MatchError) return null; throw err; }
    }
    case 'transformer run': case 'transformer tapped': {
      const [steps, r] = takeList(w);
      const seen: number[][] = [];
      let t = transformer<number, number[]>();
      for (const s of steps) {
        if (s[0] === 'm') t = t.map(unary(s.slice(2)));
        else if (s[0] === 'f') t = t.filter(test(s.slice(2)));
        else t = t.tap((now) => { seen.push([...now]); });
      }
      const result = t.build()(takeList(r)[0].map(int));
      return form === 'run' ? result : `${show(result)} ${show(seen)}`;
    }
    case 'validator validate': { const [ps, r] = takePairs(w); return showChecked(V.validate(int(r[0]), ...ps.map(([p, m]) => rule(p, m)))); }
    case 'validator all': { const [ps, r] = takePairs(w); return showChecked(V.validator(...ps.map(([p, m]) => ({ check: test(p), message: m })))(int(r[0]))); }
    case 'validator or': return showChecked(V.or(rule(w[0], w[1]), rule(w[2], w[3]))(int(w[4])));
    case 'validator map': return showChecked(V.map(rule(w[0], w[1]), unary(w[2]))(int(w[3])));
    case 'batch chunk': return batch(takeList(w.slice(1))[0].map(int), int(w[0]));
    case 'batch run': {
      // batchBy gives a promise (the SPEC says so); the answer is a promise too and the loop below waits for it.
      // The work answers at once for one chunk and with a promise for the next, so both kinds are waited for.
      const bad = int(w[1]);
      let calls = 0;
      const work = (c: number[]): number | Promise<number> => {
        calls++;
        if (c.includes(bad)) throw new Failed('boom');
        const sum = c.reduce((a, b) => a + b, 0);
        return calls % 2 ? sum : Promise.resolve(sum);
      };
      return batchBy(takeList(w.slice(2))[0].map(int), int(w[0]), work).then(
        (sums) => `${calls} ok:${show(sums)}`,
        (err) => { if (err instanceof Failed) return `${calls} err:${err.message}`; throw err; },
      );
    }
    default: return MISSING;
  }
}

/** One case at a time, in order. An answer that is a promise (an async brick) is waited for before the next case starts. */
async function main(): Promise<void> {
  const out: string[] = [];
  for (const line of readFileSync(0, 'utf8').split('\n')) {
    if (line === '') continue;
    const w = line.split(' ');
    let answer: string;
    try {
      let v = level0(w[0], w[1], w.slice(2));
      if (v === MISSING) v = level1(w[0], w[1], w.slice(2));
      if (v === MISSING) v = level2(w[0], w[1], w.slice(2));
      if (v instanceof Promise) v = await v;
      answer = v === MISSING ? '-' : show(v);
    } catch (err) {
      answer = 'raised ' + (err instanceof Error ? err.constructor.name + ': ' + err.message : String(err));
    }
    out.push(answer);
  }
  process.stdout.write(out.map((a) => a + '\n').join(''));
}
main();
