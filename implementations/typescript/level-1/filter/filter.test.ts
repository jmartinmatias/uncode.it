import { filter, filterAsync } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

function deepEqual(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b)
}

async function run() {
  // S1: Basic filtering — keep even numbers
  await test('S1: keep even numbers', () =>
    deepEqual(filter((x: number) => x % 2 === 0)([1, 2, 3, 4, 5]), [2, 4]))

  // S2: Filter strings by length
  await test('S2: filter strings by length', () =>
    deepEqual(filter((s: string) => s.length > 3)(['hi', 'hello', 'hey', 'world']), ['hello', 'world']))

  // S3: Empty collection → empty result
  await test('S3: empty collection → empty', () =>
    deepEqual(filter((x: number) => x > 0)([]), []))

  // S4: No matches → empty result
  await test('S4: no matches → empty', () =>
    deepEqual(filter((x: number) => x > 100)([1, 2, 3]), []))

  // S5: All match → all elements (new reference)
  await test('S5: all match → all elements', () => {
    const input = [1, 2, 3]
    const result = filter((x: number) => x > 0)(input)
    return deepEqual(result, [1, 2, 3]) && result !== input
  })

  // S6: Preserves order
  await test('S6: preserves order', () =>
    deepEqual(filter((x: number) => x % 2 !== 0)([5, 1, 4, 2, 3]), [5, 1, 3]))

  // S7: Predicate receives index as second argument
  await test('S7: predicate receives index', () =>
    deepEqual(filter((_: number, i: number) => i % 2 === 0)([10, 20, 30, 40, 50]), [10, 30, 50]))

  // S8: Truthy predicate — 1 passes
  await test('S8: truthy — 1 passes', () =>
    deepEqual(filter(() => (1 as unknown as boolean))([1, 2, 3]), [1, 2, 3]))

  // S9: Falsy predicate — 0 fails
  await test('S9: falsy — 0 fails', () =>
    deepEqual(filter(() => (0 as unknown as boolean))([1, 2, 3]), []))

  // S10: Does not mutate original collection
  await test('S10: no mutation', () => {
    const input = [1, 2, 3, 4]
    filter((x: number) => x > 2)(input)
    return deepEqual(input, [1, 2, 3, 4])
  })

  // S11: Predicate throws → filter throws
  await test('S11: predicate throws → filter throws', () => {
    try {
      filter(() => { throw new Error('bad predicate') })([1])
      return false
    } catch (e) {
      return (e as Error).message === 'bad predicate'
    }
  })

  // S12: Returns a function (curried)
  await test('S12: returns a function', () =>
    typeof filter((x: number) => x > 0) === 'function')

  // S13: Composable — filter then filter
  await test('S13: composable', () => {
    const positives = filter((x: number) => x > 0)
    const evens = filter((x: number) => x % 2 === 0)
    return deepEqual(evens(positives([-2, -1, 0, 1, 2, 3, 4])), [2, 4])
  })

  // S14: Works with Set (any Iterable)
  await test('S14: works with Set iterable', () => {
    const s = new Set([1, 2, 3, 4, 5])
    return deepEqual(filter((x: number) => x > 3)(s), [4, 5])
  })

  // S15: Filter objects
  await test('S15: filter objects', () => {
    const users = [{ name: 'Alice', age: 25 }, { name: 'Bob', age: 16 }, { name: 'Carol', age: 30 }]
    const adults = filter((u: { name: string; age: number }) => u.age >= 18)(users)
    return deepEqual(adults, [{ name: 'Alice', age: 25 }, { name: 'Carol', age: 30 }])
  })

  // S16: Async basic
  await test('S16: async basic', async () => {
    const result = await filterAsync(async (x: number) => x > 2)([1, 2, 3, 4, 5])
    return deepEqual(result, [3, 4, 5])
  })

  // S17: Async — empty collection
  await test('S17: async empty collection', async () => {
    const result = await filterAsync(async (x: number) => x > 0)([])
    return deepEqual(result, [])
  })

  // S18: Async — predicate throws → filterAsync throws
  await test('S18: async predicate throws → throws', async () => {
    try {
      await filterAsync(async () => { throw new Error('async fail') })([1])
      return false
    } catch (e) {
      return (e as Error).message === 'async fail'
    }
  })

  // S19: Async — returns a function
  await test('S19: async returns a function', () =>
    typeof filterAsync((x: number) => x > 0) === 'function')

  // S20: Async — preserves order
  await test('S20: async preserves order', async () => {
    const result = await filterAsync(async (x: number) => x % 2 !== 0)([5, 2, 3, 8, 1])
    return deepEqual(result, [5, 3, 1])
  })

  // Spec S13, S15: the rules proved in Lean (23 Nov 2026)
  // filter_calls_the_test_once_per_element, filter_first_time_keeps_no_repeats
  await test('spec S13: the predicate is called exactly once per element', () => {
    const seen = new Set<number>()
    const firstOfEach = (x: number) => { if (seen.has(x)) return false; seen.add(x); return true }
    return filter(firstOfEach)([1, 2, 1, 3, 2]).join(',') === '1,2,3'
  })
  await test('spec S15: a plain function that returns a promise is waited for', async () => {
    return (await filterAsync((x: number) => Promise.resolve(x > 1))([1, 2, 3])).join(',') === '2,3'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`filter: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
