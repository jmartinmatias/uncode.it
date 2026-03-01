/**
 * clone — Holdout Scenario Tests
 */
import { clone } from './index';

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
    console.log(`❌ ${name} — threw: ${e}`);
    failed++;
  }
}

function arraysEqual(a: any[], b: any[]): boolean {
  if (a.length !== b.length) return false;
  return a.every((v, i) => v === b[i]);
}

// S1: Object — new reference
test('S1: Object — new reference', () => {
  const a = { x: 1 };
  const b = clone(a);
  return b !== a && b.x === 1;
});

// S2: Deep clone — nested objects independent
test('S2: Deep clone — nested objects independent', () => {
  const a = { x: { y: 1 } };
  const b = clone(a);
  b.x.y = 99;
  return a.x.y === 1;
});

// S3: Array
test('S3: Array', () => {
  const a = [1, [2, 3]];
  const b = clone(a);
  (b[1] as number[]).push(4);
  return arraysEqual(a[1] as number[], [2, 3]);
});

// S4: Primitives pass through
test('S4a: clone(42) → 42', () => clone(42) === 42);
test('S4b: clone("hello") → "hello"', () => clone("hello") === "hello");
test('S4c: clone(true) → true', () => clone(true) === true);
test('S4d: clone(null) → null', () => clone(null) === null);
test('S4e: clone(undefined) → undefined', () => clone(undefined) === undefined);

// S5: Date
test('S5: Date', () => {
  const d = new Date("2026-02-20");
  const c = clone(d);
  c.setFullYear(2000);
  return d.getFullYear() === 2026;
});

// S6: RegExp
test('S6: RegExp', () => {
  const r = /test/gi;
  const c = clone(r);
  return c.source === "test" && 
         c.flags.includes("g") && 
         c.flags.includes("i") && 
         c !== r;
});

// S7: Circular reference — no infinite loop
test('S7: Circular reference — no infinite loop', () => {
  const a: any = { x: 1 };
  a.self = a;
  const b = clone(a);
  return b.self === b && b.self !== a;
});

// S8: Mutation of clone doesn't affect original
test('S8: Mutation of clone doesn\'t affect original', () => {
  const a = { items: [1, 2], nested: { deep: true } };
  const b = clone(a);
  b.items.push(3);
  b.nested.deep = false;
  return arraysEqual(a.items, [1, 2]) && a.nested.deep === true;
});

// S9: Functions returned as-is
test('S9: Functions returned as-is', () => {
  const fn = (x: number) => x * 2;
  return clone(fn) === fn;
});

// S10: Empty structures
test('S10a: clone({}) → {}', () => {
  const c = clone({});
  return typeof c === 'object' && c !== null && Object.keys(c).length === 0;
});
test('S10b: clone([]) → []', () => {
  const c = clone([]);
  return Array.isArray(c) && c.length === 0;
});

// S11: Map and Set
test('S11: Map', () => {
  const m = new Map([["a", { x: 1 }]]);
  const c = clone(m);
  c.get("a")!.x = 99;
  return m.get("a")!.x === 1;
});

// S12: Symbol keys preserved
test('S12: Symbol keys preserved', () => {
  const s = Symbol("key");
  const a = { [s]: "value" };
  const b = clone(a);
  return b[s] === "value";
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
