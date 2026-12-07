/**
 * valid-text — the scenarios of specs/level-0/valid-text/SCENARIOS.md and the rules proved in
 * proofs/lean/Uncode/Level0.lean (valid_text_*), on many generated texts.
 */
import { MAX_DEPTH, valid, repaired, tooDeep, validValue } from './index';

let passed = 0;
let failed = 0;

function test(name: string, fn: () => boolean) {
  try {
    if (fn()) {
      console.log(`✅ ${name}`);
      passed++;
    } else {
      console.log(`❌ ${name}`);
      failed++;
    }
  } catch (e) {
    console.log(`❌ ${name} — ${(e as Error).message}`);
    failed++;
  }
}

const HI = '\ud83d';
const LO = '\ude00'; // the two halves of U+1F600
const POOL = [0x41, 0x7a, 0, 0x7f, 0x80, 0x7ff, 0x800, 0xe9, 0x4e2d, 0xd7ff, 0xd800, 0xd83d, 0xdbff, 0xdc00, 0xde00, 0xdfff,
  0xe000, 0xfffd, 0xffff, 0x10000, 0x1f600, 0x10ffff];

// A small fixed generator, so that the same texts are made on every run.
function texts(n = 4000, seed = 20261207): string[] {
  let s = seed >>> 0;
  const next = (k: number): number => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return Math.floor((s / 4294967296) * k);
  };
  const out: string[] = [];
  for (let i = 0; i < n; i++) {
    let t = '';
    for (let j = next(9); j > 0; j--) t += String.fromCodePoint(POOL[next(POOL.length)]);
    out.push(t);
  }
  return out;
}

/** The Lean definition vtRepaired, on the code points of the text. */
function modelRepaired(points: number[]): number[] {
  const out: number[] = [];
  for (let i = 0; i < points.length; i++) {
    const c = points[i];
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < points.length && points[i + 1] >= 0xdc00 && points[i + 1] <= 0xdfff) {
      out.push(0x10000 + (c - 0xd800) * 0x400 + (points[i + 1] - 0xdc00));
      i++;
    } else out.push(c >= 0xd800 && c <= 0xdfff ? 0xfffd : c);
  }
  return out;
}
const points = (t: string): number[] => Array.from(t, (ch) => ch.codePointAt(0) as number);
const units = (t: string): number[] => t.split('').map((ch) => ch.charCodeAt(0));
const same = (a: number[], b: number[]): boolean => a.length === b.length && a.every((x, i) => x === b[i]);
const ALL = texts();

// S1: valid
test('S1: text without a lone surrogate is valid', () =>
  ['', 'a', 'pay 😀', '\ufffd', '\ud7ff\ue000', '\u{10000}\u{10ffff}', '\x00', HI + LO].every(valid));
test('S1: text with a lone surrogate is not valid', () =>
  ['\ud800', '\udfff', 'a\udc00b', HI, LO, LO + HI, HI + HI + LO, HI + LO + LO].every((t) => !valid(t)));
test('S1: a pair is the character it stands for', () => HI + LO === '\u{1f600}' && valid(HI + LO));

// S2: repaired
test('S2: a lone surrogate is read as U+FFFD', () =>
  repaired('a\ud800') === 'a\ufffd' && repaired('\udc00') === '\ufffd' && repaired('\ud800a\udc00') === '\ufffda\ufffd' &&
  repaired(LO + HI) === '\ufffd\ufffd');
test('S2: a pair is kept', () =>
  repaired(HI + LO) === '\u{1f600}' && repaired('\ud800' + HI + LO) === '\ufffd\u{1f600}' && repaired(HI + LO + LO) === '\u{1f600}\ufffd');
test('S2: valid text comes back as it is', () => ['', 'a', 'pay 😀 \ufffd'].every((t) => repaired(t) === t));
test('S2: repaired is what the UTF-8 encoder writes', () =>
  ALL.every((t) => Buffer.from(repaired(t), 'utf8').equals(Buffer.from(t, 'utf8'))));

// S3: the rules, on generated texts
test('S3: repaired agrees with the Lean definition', () =>
  ALL.every((t) => same(points(repaired(t)), modelRepaired(units(t)))));
test('S3: repaired is valid (valid_text_repaired_is_valid)', () => ALL.every((t) => valid(repaired(t))));
test('S3: valid exactly when repair changes nothing (valid_text_valid_iff_unchanged)', () =>
  ALL.every((t) => valid(t) === (repaired(t) === t)));
test('S3: valid exactly when the model finds no surrogate after joining pairs', () =>
  ALL.every((t) => valid(t) === points(t).every((c) => c < 0xd800 || c > 0xdfff)));
test('S3: repaired twice is repaired once (valid_text_repaired_twice)', () =>
  ALL.every((t) => repaired(repaired(t)) === repaired(t)));
test('S3: repaired is never longer (valid_text_repaired_not_longer)', () =>
  ALL.every((t) => repaired(t).length <= t.length));
test('S3: two valid texts side by side are valid', () =>
  ALL.slice(1).every((b, i) => !(valid(ALL[i]) && valid(b)) || valid(ALL[i] + b)));
test('S3: repair is of the whole text (valid_text_repair_is_not_piecewise)', () =>
  repaired(HI + LO) !== repaired(HI) + repaired(LO));
test('S3: two texts can repair alike (valid_text_repair_collides)', () =>
  HI.charCodeAt(0) !== LO.charCodeAt(0) && repaired(HI) === repaired(LO) &&
  ALL.every((t) => valid(t) || (repaired(t) !== t && Buffer.from(repaired(t), 'utf8').equals(Buffer.from(t, 'utf8')))));
test('S3: valid texts with the same bytes are the same text (valid_text_same_bytes_same_text)', () => {
  const seen = new Map<string, string>();
  for (const t of ALL) {
    if (!valid(t)) continue;
    const raw = Buffer.from(t, 'utf8').toString('hex');
    if (seen.has(raw) && seen.get(raw) !== t) return false;
    seen.set(raw, t);
  }
  return true;
});

// S4: a value
test('S4: a value is valid when every text in it is', () =>
  [null, undefined, 1.5, true, 'a', [], { k: ['a', ['b', { c: '😀' }]], n: 1 }, () => '\ud800', 10n].every((v) => validValue(v)));
test('S4: text that is not valid is found in an item, a key and a value', () =>
  ['\ud800', ['a', ['\ud800']], { k: { 'x\ud800': 1 } }, { k: { x: '\ud800' } }, [{ a: [LO] }]].every((v) => !validValue(v)));
// Until 7 Dec 2026 such a value was looked into once and was valid when its other items were. It never
// ends, so hash cannot take it: now it is too deep, and so not valid.
test('S4: a value that holds itself is too deep', () => {
  const loop: unknown[] = ['a'];
  loop.push(loop);
  const o: Record<string, unknown> = { a: 1 };
  o.self = o;
  return tooDeep(loop) && !validValue(loop) && tooDeep(o) && !validValue(o);
});
test('S4: a value used twice is not valid when its text is not', () => {
  const shared = ['\ud800'];
  const good = ['a'];
  return !validValue([shared, shared]) && !validValue({ a: shared, b: shared }) && validValue([good, good]);
});
test('S4: a deep value is looked into all the way', () => {
  let v: unknown = '\ud800';
  for (let i = 0; i < 2000; i++) v = [v];
  return !validValue(v);
});

// S7: how deep
const nested = (depth: number, leaf: unknown = 'a', obj = false): unknown => {
  let v = leaf;
  for (let i = 0; i < depth; i++) v = obj ? { k: v } : [v];
  return v;
};
test('S7: within the limit the check is exact', () => // valid_text_value_checked_exact_within
  [false, true].every((obj) => [0, 1, MAX_DEPTH - 1, MAX_DEPTH].every((depth) =>
    !tooDeep(nested(depth, 'a', obj)) && validValue(nested(depth, 'a', obj)) && validValue(nested(depth, 1, obj)) &&
    !validValue(nested(depth, '\ud800', obj)))) && !validValue(nested(MAX_DEPTH - 1, { 'k\udfff': 1 })));
test('S7: beyond the limit the value is refused', () => // valid_text_value_too_deep_refused, valid_text_value_checked_cannot_miss
  MAX_DEPTH === 200 && [false, true].every((obj) => [MAX_DEPTH + 1, MAX_DEPTH + 2, 1001, 100_000].every((depth) =>
    (['a', '\ud800', 1, null] as unknown[]).every((leaf) => tooDeep(nested(depth, leaf, obj)) && !validValue(nested(depth, leaf, obj))))) &&
  tooDeep(nested(MAX_DEPTH, [])) && !tooDeep(nested(MAX_DEPTH - 1, [])) && // an empty list counts
  tooDeep(['\ud800', nested(MAX_DEPTH + 1)]) && tooDeep([nested(MAX_DEPTH + 1), '\ud800']));
test('S7: the limit can be given', () =>
  !tooDeep('a', 0) && tooDeep([], 0) && !tooDeep([[]], 2) && tooDeep([[[]]], 2) &&
  !tooDeep([1, [2, [3]], { k: [4] }], 3) && tooDeep([1, [2, [3]], { k: [[4]] }], 3) &&
  validValue([['a']], 2) && !validValue([[['a']]], 2));
test('S7: a value that is wide or shared does not take long', () => {
  let v: unknown = ['a'], bad: unknown = ['\ud800'], deep: unknown = 'a';
  for (let i = 0; i < 60; i++) { v = [v, v]; bad = [bad, bad]; } // 2 ** 60 paths to the bottom, and 61 lists
  for (let i = 0; i < MAX_DEPTH + 1; i++) deep = [deep, deep];
  const shared = nested(MAX_DEPTH - 3); // reached first near the top and then deeper down: counted at its deepest
  const wide: unknown[] = Array.from({ length: 200_000 }, (_, i) => i);
  return !tooDeep(v) && validValue(v) && !validValue(bad) && tooDeep(deep) && !validValue(deep) &&
    !tooDeep([shared, [[shared]]]) && tooDeep([shared, [[[[shared]]]]]) && tooDeep([[[[[shared]]]], shared]) &&
    validValue(wide) && !validValue([...wide, '\udc00']);
});

console.log(`\n${passed} passed, ${failed} failed`);
if (failed > 0) process.exit(1);
