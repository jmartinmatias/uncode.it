// TypeScript level 0 hash on the tagged values of scripts/hash_diff.py.
import { readFileSync } from 'node:fs';
import { hash } from '../implementations/typescript/level-0/hash/index';

type Tagged = [string, ...unknown[]];
const text = (cps: number[]): string => cps.map((c) => String.fromCodePoint(c)).join('');
function native(t: Tagged): unknown {
  const [tag, v] = t;
  if (tag === 'n') return null;
  if (tag === 'b') return v;
  if (tag === 'f') return Buffer.from(v as string, 'hex').readDoubleBE(0);
  if (tag === 'i') return Number(v);
  if (tag === 's') return text(v as number[]);
  if (tag === 'l') return (v as Tagged[]).map(native);
  const o: Record<string, unknown> = {};
  for (const [k, x] of v as [number[], Tagged][]) Object.defineProperty(o, text(k), { value: native(x), enumerable: true, writable: true, configurable: true });
  return o;
}
const cases = JSON.parse(readFileSync(0, 'utf8')) as Tagged[];
process.stdout.write(JSON.stringify(cases.map((c) => { try { return hash(native(c)); } catch { return 'error'; } })));
