/**
 * converge — Holdout Scenario Tests
 */
import { converge } from './index';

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

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const length = (xs: number[]) => xs.length;

test('S1: average = converge(divide, sum, length)', () => converge((a: number, b: number) => a / b, sum, length)([2, 4, 6]) === 4);
test('S2: side by side into a pair', () => {
  const p = converge((a: number, b: number) => [a, b] as const, (x: number) => x + 1, (x: number) => x * 2)(5);
  return p[0] === 6 && p[1] === 10;
});
test('S3: S form, converge(add, identity, g)', () => converge((x: number, y: number) => x + y, (x: number) => x, (x: number) => x * 10)(3) === 33);
test('S4: each branch runs once', () => {
  let fc = 0, gc = 0;
  converge((a: number, b: number) => a + b, (x: number) => { fc++; return x; }, (x: number) => { gc++; return x; })(1);
  return fc === 1 && gc === 1;
});
test('S5: lazy, nothing runs until called', () => {
  let calls = 0;
  converge((a: number, b: number) => { calls++; return a + b; }, (x: number) => { calls++; return x; }, (x: number) => { calls++; return x; });
  return calls === 0;
});
test('S6: errors propagate', () => {
  try {
    converge((a: number, b: number) => a + b, (x: number) => x, (_: number): number => { throw new Error('boom'); })(1);
    return false;
  } catch (e) {
    return (e as Error).message === 'boom';
  }
});
test('Law: compose(h, converge(c, f, g)) = converge(c, f∘h, g∘h)', () => {
  const h = (s: string) => s.length;
  const c = (a: number, b: number) => a * 100 + b;
  const f = (x: number) => x + 1, g = (x: number) => x * 2;
  const left = (s: string) => converge(c, f, g)(h(s));
  const right = converge(c, (s: string) => f(h(s)), (s: string) => g(h(s)));
  return ['', 'a', 'hello'].every(s => left(s) === right(s));
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
