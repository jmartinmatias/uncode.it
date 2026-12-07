// TypeScript level 0 valid-text on the texts of scripts/valid_text_diff.py, read from JSON text
// (a "\ud800" escape gives a lone surrogate). One line for each: valid, the code points of the
// repair, its UTF-8 bytes.
import { readFileSync } from 'node:fs';
import { valid, repaired } from '../implementations/typescript/level-0/valid-text/index';

const texts = JSON.parse(readFileSync(0, 'utf8')) as string[];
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
process.stdout.write(JSON.stringify(texts.map(row)));
