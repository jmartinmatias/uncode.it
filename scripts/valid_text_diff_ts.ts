// TypeScript level 0 valid-text on the cases of scripts/valid_text_diff.py. The texts are read from
// JSON text (a "\ud800" escape gives a lone surrogate); one line for each: valid, the code points of
// the repair, its UTF-8 bytes. The values are built here from five numbers (see
// proofs/lean/diff/ValidTextDiff.lean); one line for each: too deep, validValue.
import { readFileSync } from 'node:fs';
import { valid, repaired, tooDeep, validValue } from '../implementations/typescript/level-0/valid-text/index';

const cases = JSON.parse(readFileSync(0, 'utf8')) as { texts: string[]; values: number[][] };
const row = (t: string): string => {
  const r = repaired(t);
  // The code points are read unit by unit, so that a surrogate left in the repair would be seen.
  const points: number[] = [];
  for (let i = 0; i < r.length; i++) {
    const u = r.charCodeAt(i);
    const next = i + 1 < r.length ? r.charCodeAt(i + 1) : 0;
    if (u >= 0xd800 && u <= 0xdbff && next >= 0xdc00 && next <= 0xdfff) {
      points.push(0x10000 + (u - 0xd800) * 0x400 + (next - 0xdc00));
      i++;
    } else points.push(u);
  }
  return `${valid(t) ? 1 : 0} | ${points.join(' ')} | ${Array.from(Buffer.from(r, 'utf8')).join(' ')}`;
};
const BAD = '\ud800';
const built = ([, depth, shape, leaf, side]: number[]): unknown => {
  let v: unknown = [(): unknown => 'a', (): unknown => BAD, (): unknown => 1.5, (): unknown => [], (): unknown => ({ ['k\udc00']: null })][leaf]();
  for (let i = depth; i > 0; i--) v = shape === 1 || (shape === 2 && (i - 1) % 2 === 1) ? { k: v } : [v];
  return side === 0 ? v : side === 1 ? [BAD, v] : side === 2 ? [v, BAD] : ['a', v];
};
const valueRow = (c: number[]): string => {
  const v = built(c);
  return `${tooDeep(v, c[0]) ? 1 : 0} ${validValue(v, c[0]) ? 1 : 0}`;
};
process.stdout.write(JSON.stringify({ texts: cases.texts.map(row), values: cases.values.map(valueRow) }));
