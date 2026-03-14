/**
 * HOLDOUT SCENARIO RUNNER for: tap
 *
 * Tests from SCENARIOS.md — the holdout set.
 */

import { tap } from './index';
import { identity } from '../identity/index';

let passed = 0;
let failed = 0;

function test(name: string, fn: () => boolean) {
  try {
    const result = fn();
    if (result) {
      passed++;
      console.log(`✅ ${name}`);
    } else {
      failed++;
      console.log(`❌ ${name}`);
    }
  } catch (e) {
    failed++;
    console.log(`❌ ${name} — threw: ${e}`);
  }
}

function testThrows(name: string, fn: () => void, expectedMsg?: string) {
  try {
    fn();
    failed++;
    console.log(`❌ ${name} — expected to throw but didn't`);
  } catch (e) {
    passed++;
    console.log(`✅ ${name}`);
  }
}

console.log('\n🧪 HOLDOUT SCENARIOS: tap\n');

// Helper: minimal pipe for testing
function pipe<T>(...fns: Array<(x: any) => any>): (x: T) => any {
  return (x: T) => fns.reduce((acc, fn) => fn(acc), x);
}

// S1: Returns original value
test('S1: tap(fn)(42) → 42', () => tap((x: number) => { /* side effect */ })(42) === 42);

// S2: Side effect executes
test('S2: Side effect executes', () => {
  const log: number[] = [];
  const result = tap((x: number) => log.push(x))(42);
  return log.length === 1 && log[0] === 42 && result === 42;
});

// S3: Ignores fn return value
test('S3: Ignores fn return value', () => tap((x: number) => x * 100)(42) === 42);

// S4: In a pipe
test('S4: In a pipe', () => {
  const log: number[] = [];
  const result = pipe<number>(
    (x: number) => x + 1,
    tap((x: number) => log.push(x)),
    (x: number) => x * 2
  )(5);
  return result === 12 && log.length === 1 && log[0] === 6;
});

// S5: Multiple taps
test('S5: Multiple taps', () => {
  const log1: number[] = [];
  const log2: number[] = [];
  pipe<number>(
    tap((x: number) => log1.push(x)),
    (x: number) => x + 1,
    tap((x: number) => log2.push(x))
  )(5);
  return log1[0] === 5 && log2[0] === 6;
});

// S6: tap(identity) is no-op
test('S6: tap(identity)(42) → 42', () => tap(identity)(42) === 42);

// S7: Error propagation
testThrows('S7: Error propagates', () => {
  tap(() => { throw 'boom'; })(42);
});

// S8: Does not mutate return (but CAN mutate the object — that's the side-effect window)
test('S8: Return reference unchanged', () => {
  const obj: { a: number; b?: number } = { a: 1 };
  const result = tap((x: typeof obj) => { x.b = 2; })(obj);
  return result === obj; // same reference returned
});

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
console.log(`tap: ${passed}/${passed + failed} scenarios passed`);
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`);
else console.log(`❌ ${failed} FAILED`);
if (failed > 0) process.exit(1);
