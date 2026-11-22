/**
 * Level −1 substrate probe: what uncode needs from JavaScript, and the facts where it differs.
 * See specs/level-neg1/SUBSTRATE.md.
 */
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

// What uncode relies on
test('1 Function values: passed, returned, stored', () => {
  const twice = (f: (x: number) => number) => (x: number) => f(f(x));
  const fs = [twice((x) => x + 1)];
  return fs[0](1) === 3;
});
test('2 Closures keep their variables', () => {
  const make = (v: number) => () => v;
  const a = make(1), b = make(2);
  return a() === 1 && b() === 2;
});
test('3 Recursion at least 500 deep', () => {
  const depth = (n: number): number => (n === 0 ? 0 : 1 + depth(n - 1));
  return depth(500) === 500;
});
test('4 Short-circuit: and/or skip the second operand', () => {
  let ran = false;
  const second = () => { ran = true; return true; };
  const r1 = false && second();
  const r2 = true || second();
  return r1 === false && r2 === true && !ran;
});
test('5 Exceptions propagate and can be caught', () => {
  const deep = (n: number): number => { if (n === 0) throw new Error('deep'); return deep(n - 1); };
  try { deep(50); return false; } catch (e) { return (e as Error).message === 'deep'; }
});
test('6 Concurrency: a Promise resolves later without blocking', () => {
  let later = false;
  Promise.resolve().then(() => { later = true; });
  return later === false;
});
test('7 Ordered lists keep insertion order', () => {
  const xs: number[] = []; xs.push(3); xs.push(1); xs.push(2);
  return xs.join() === '3,1,2';
});

// Facts that differ between languages (a change here means the spec table needs updating)
test('8 Key order: Map and object keep insertion order', () => {
  const m = new Map([['b', 1], ['a', 2]]);
  return [...m.keys()].join('') === 'ba' && Object.keys({ b: 1, a: 2 }).join('') === 'ba';
});
test('9a Numbers: exact only up to 2^53 − 1', () =>
  Number.MAX_SAFE_INTEGER === 2 ** 53 - 1 && 2 ** 53 + 1 === 2 ** 53);
test('9b Numbers: NaN is not equal to itself under ===', () => !(NaN === NaN));
test('9c Numbers: −0 equals 0', () => 0 === -0);
test('9d Numbers: 0.1 + 0.2 is not 0.3 at run time', () => {
  const a = 0.1, b = 0.2;
  return a + b !== 0.3;
});
test('9e Numbers: true is not 1, and 1 is 1.0 (one number type)', () =>
  (true as unknown) !== 1 && 1 === 1.0);
test('10a Text: compares UTF-16 code units, so "😀" sorts before "｡"', () => '😀' < '｡');
test('10b Text: "😀" has length 2 (UTF-16 units)', () => '😀'.length === 2);
test('Recursion: depth before failure is at least 5,000', () => {
  let d = 0;
  const r = (n: number): number => { d = n; return r(n + 1); };
  try { r(0); } catch { /* stack exhausted */ }
  return d >= 5000;
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
