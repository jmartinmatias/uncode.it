/**
 * hash — Holdout Scenario Tests
 */
import { hash, canonical } from './index';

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

const VECTORS: [string, unknown, string][] = [
  ["nothing", null, '1b16b1df538ba12dc3f97edbb85caa7050d46c148134290feba80f8236c83db9'],
  ["true", true, 'e3b98a4da31a127d4bde6e43033f66ba274cab0eb7eb1c70ec41402bf6273dd8'],
  ["false", false, '252f10c83610ebca1a059c0bae8255eba2f95be4d1d7bcfa89d7248a82d9f111'],
  ["0", 0, '594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9'],
  ["1", 1, '612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027'],
  ["-1", -1, '7eadebe40c38c0aa8e4932b8a83b2dbcc47dfc30ec4e8a3e50e5eeed4e149921'],
  ["1.0", 1.0, '612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027'],
  ["-0.0", -0, '594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9'],
  ["0.5", 0.5, '41c49501208f08286c5ccc26f6446c38ac83002cf6e984dfb13d97008ba9761f'],
  ["-2.5", -2.5, '9b8d474243120232ea589f07c8a547e81c843a3d46ff30c404511c1d9e126119'],
  ["nan", NaN, 'bbec6ee580df2035986c9efb13e0bb1cd3dd46781ba11dd2f86af29abf88ec38'],
  ["inf", Infinity, 'c5b0c71bd7997d9698ae1436cba567e54c7fd1a2be449fed468c7c83576589a8'],
  ["-inf", -Infinity, '3a6f3154f0c7261706bf44ea4b21886822961425cdbb23e1f601492cc34f3be6'],
  ["2^53", 9007199254740992, '9178a7eb4d6185b311ac02e50d0f5c9bb0df22a319cede0a7223b1496b0a9a82'],
  ["1e300", 1e300, 'd893d209719d8cb003b8c679220b12d30f000b9844ec3087d4e819a949684031'],
  ["empty text", '', 'fb912574cecad54c6a0bc75b46172350b6374929d602d5fbcb4ca0ec831fd532'],
  ["a", 'a', 'e34d1fb77f49bbb61fc021a215de81cfc20d1bc08b902d51638e62ddd44e50eb'],
  ["e acute", '\u00e9', '0566c2f70ee0c7b722fdbd0dae5e0e79e0e84ab169d7956b688da7823e471650'],
  ["emoji", '\u{1F600}', '81509bcc027debace3d85bf16263e065852bf1b58825c19c0a06e04a88d63a24'],
  ["empty list", [], '0db2e8105005bd716261bab87ab0dafb638c42e4ff9c41bec5c39a735053dfc8'],
  ["mixed list", [1, 'a', null], '1f5592de1caf1a767db39d3cd59ac007c377f86abd5671fc62aed1485a870e41'],
  ["empty object", {}, '6ca6486412ffd97e14bd93d83faa44cc5b39ddf8a945875c3dc9192193db2bad'],
  ["object", { b: 1, a: [true] }, 'b723bf4f504f78728c9554c8de65acfd4a207e1245f04cde0f5ae5efa11dfec2'],
  ["nested", { k: [{ x: 0.5 }, []], '\u{1F600}': '\uFF61' }, 'ae58d9582bfd88f9e0ebe68460b55a9db4a4511a39534f25986e6b627dae4d66'],
];

for (const [name, value, expected] of VECTORS) {
  test(`S6: shared vector ${name}`, () => hash(value) === expected);
}
test('S1: deterministic', () => VECTORS.every(([, v]) => hash(v) === hash(v)));
test('S2: respects equals', () =>
  hash(1) === hash(1.0) && hash(0) === hash(-0) && hash(NaN) === hash(NaN) &&
  hash({ a: 1, b: 2 }) === hash({ b: 2, a: 1 }) && hash(2 ** 60) === hash(BigInt(2) ** BigInt(60)));
test('S3: 64 lowercase hex characters', () => VECTORS.every(([, v]) => /^[0-9a-f]{64}$/.test(hash(v))));
test('S4: a function has no hash', () => {
  try { hash((x: number) => x); return false; } catch (e) { return e instanceof TypeError; }
});
test('S5: SHA-256 of "abc"', () => canonical('abc').toString() === 's3:abc' &&
  require('node:crypto').createHash('sha256').update('abc').digest('hex') === 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
test('true is not 1, text is not a number, a list is not an object', () =>
  hash(true) !== hash(1) && hash('1') !== hash(1) && hash([]) !== hash({}) && hash(['ab']) !== hash(['a', 'b']));
test('object keys sort by code point, not UTF-16', () =>
  canonical({ '\u{1F600}': 1, '\uFF61': 2 }).toString().indexOf('\uFF61') < canonical({ '\u{1F600}': 1, '\uFF61': 2 }).toString().indexOf('\u{1F600}'));

// 29-30 Nov 2026: a lone surrogate is U+FFFD (the vector is the same in Python and Go), and two keys
// that become the same text are refused.
test('a lone surrogate is the replacement character; the shared vector', () =>
  hash('A1\ud800') === hash('A1\ufffd') &&
  hash({ '\ud800': 1, '\ue000': 2 }) === 'ede0e06060ad27d2dddd736a6e168896af9b6211769a4d6b3d8ee0583cae3a85');
test('two keys that become the same text are refused', () => {
  try { hash({ '\ud800': 1, '\udfff': 2 }); return false; } catch (e) { return e instanceof TypeError; }
});

// 7 Dec 2026: a value nested deeper than 200 lists and objects is refused (the vectors are the same
// in Python and Go). There was no limit: a few thousand levels down the stack overflowed.
const nested = (depth: number, leaf: unknown = 'a', obj = false): unknown => {
  let v = leaf;
  for (let i = 0; i < depth; i++) v = obj ? { k: v } : [v];
  return v;
};
const tooDeep = (v: unknown): boolean => {
  try { hash(v); return false; } catch (e) { return e instanceof TypeError && e.message.includes('hash: a value nested deeper than 200 lists and objects'); }
};
test('a value nested up to the limit has a hash; the shared vectors', () =>
  hash(nested(200)) === 'b2ed7a62a3d47f48570ff6dc5c5d731f1f9dbd31aa0956ba53b8da680e167e1b' &&
  hash(nested(200, 'a', true)) === 'ee41e890d3f3595955b6183ae04b06d5c96dfb43a0174de07b6d7e3c086da22d' &&
  hash(nested(199, [])) === '691dcd5da5ba0394ba9cd31027d61e7d1d78ff280457c6b10a87b1233ceae73e');
test('a value nested deeper than the limit is refused', () =>
  [201, 202, 480, 600, 1001, 100_000].every((depth) =>
    [nested(depth), nested(depth, 'a', true), nested(depth, null), nested(depth - 1, [])].every(tooDeep)));
test('a value that holds itself is refused', () => {
  const loop: unknown[] = ['a'];
  loop.push(loop);
  const o: Record<string, unknown> = { a: 1 };
  o.self = o;
  return tooDeep(loop) && tooDeep(o);
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
