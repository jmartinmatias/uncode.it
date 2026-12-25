import {
  mapOver,
  filterBy,
  reduceInto,
  iterateUntil,
  iterateUntilReport,
  mapOverAsync,
  filterByAsync,
  reduceIntoAsync,
} from './index'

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
  // ── mapOver ────────────────────────────────────────────────────────────────

  await test('S1: mapOver doubles each element', () => {
    const result = mapOver((x: number) => x * 2)([1, 2, 3])
    return deepEqual(result, [2, 4, 6])
  })

  await test('S2: mapOver passes index', () => {
    const result = mapOver((x: number, i: number) => x + i)([10, 20, 30])
    return deepEqual(result, [10, 21, 32])
  })

  await test('S3: mapOver empty array → empty array', () => {
    const result = mapOver((x: number) => x * 2)([])
    return deepEqual(result, [])
  })

  await test('S4: mapOver does not mutate input', () => {
    const input = [1, 2, 3]
    mapOver((x: number) => x * 99)(input)
    return deepEqual(input, [1, 2, 3])
  })

  await test('S5: mapOver transforms strings', () => {
    const result = mapOver((s: string) => s.toUpperCase())(['a', 'b', 'c'])
    return deepEqual(result, ['A', 'B', 'C'])
  })

  await test('S6: mapOver returns a function', () => {
    return typeof mapOver((x: number) => x) === 'function'
  })

  await test('S7: mapOver type transform (string → number)', () => {
    const result = mapOver((s: string) => s.length)(['hi', 'hello', 'hey'])
    return deepEqual(result, [2, 5, 3])
  })

  // ── filterBy ───────────────────────────────────────────────────────────────

  await test('S8: filterBy keeps evens', () => {
    const result = filterBy((x: number) => x % 2 === 0)([1, 2, 3, 4, 5])
    return deepEqual(result, [2, 4])
  })

  await test('S9: filterBy passes index', () => {
    const result = filterBy((_: number, i: number) => i % 2 === 0)([10, 20, 30, 40])
    return deepEqual(result, [10, 30])
  })

  await test('S10: filterBy empty array → empty array', () => {
    const result = filterBy((x: number) => x > 0)([])
    return deepEqual(result, [])
  })

  await test('S11: filterBy keep none → empty array', () => {
    const result = filterBy((x: number) => x > 100)([1, 2, 3])
    return deepEqual(result, [])
  })

  await test('S12: filterBy keep all', () => {
    const result = filterBy((x: number) => x > 0)([1, 2, 3])
    return deepEqual(result, [1, 2, 3])
  })

  await test('S13: filterBy does not mutate input', () => {
    const input = [1, 2, 3, 4]
    filterBy((x: number) => x > 2)(input)
    return deepEqual(input, [1, 2, 3, 4])
  })

  await test('S14: filterBy returns a function', () => {
    return typeof filterBy((x: number) => x > 0) === 'function'
  })

  // ── reduceInto ─────────────────────────────────────────────────────────────

  await test('S15: reduceInto sums array', () => {
    const result = reduceInto((acc: number, x: number) => acc + x, 0)([1, 2, 3, 4, 5])
    return result === 15
  })

  await test('S16: reduceInto uses initial value', () => {
    const result = reduceInto((acc: number, x: number) => acc + x, 10)([1, 2, 3])
    return result === 16
  })

  await test('S17: reduceInto passes index', () => {
    const result = reduceInto((acc: number, _: number, i: number) => acc + i, 0)([10, 20, 30])
    return result === 3  // 0 + 1 + 2
  })

  await test('S18: reduceInto empty array → initial', () => {
    const result = reduceInto((acc: number, x: number) => acc + x, 42)([])
    return result === 42
  })

  await test('S19: reduceInto builds object', () => {
    const result = reduceInto(
      (acc: Record<string, number>, item: { key: string; val: number }) => {
        return { ...acc, [item.key]: item.val }
      },
      {} as Record<string, number>
    )([{ key: 'a', val: 1 }, { key: 'b', val: 2 }])
    return deepEqual(result, { a: 1, b: 2 })
  })

  await test('S20: reduceInto does not mutate input', () => {
    const input = [1, 2, 3]
    reduceInto((acc: number[], x: number) => [...acc, x], [] as number[])(input)
    return deepEqual(input, [1, 2, 3])
  })

  await test('S21: reduceInto returns a function', () => {
    return typeof reduceInto((acc: number, x: number) => acc + x, 0) === 'function'
  })

  // ── iterateUntil ───────────────────────────────────────────────────────────

  await test('S22: iterateUntil doubles until >= 100', () => {
    const result = iterateUntil(
      (n: number) => n * 2,
      (n: number) => n >= 100
    )(1)
    return result === 128
  })

  await test('S23: iterateUntil already done at initial → returns initial', () => {
    const result = iterateUntil(
      (n: number) => n + 1,
      (n: number) => n >= 0
    )(5)
    return result === 5
  })

  await test('S24: iterateUntil respects maxIter safety limit', () => {
    let steps = 0
    const result = iterateUntil(
      (n: number) => { steps++; return n + 1 },
      () => false,
      50
    )(0)
    return result === 50 && steps === 50
  })

  await test('S25: iterateUntil default maxIter = 10000', () => {
    let steps = 0
    iterateUntil(
      (n: number) => { steps++; return n + 1 },
      () => false
    )(0)
    return steps === 10000
  })

  await test('S26: iterateUntil converges to fixed point', () => {
    const result = iterateUntil(
      (s: string) => s + 'a',
      (s: string) => s.length >= 5
    )('')
    return result === 'aaaaa'
  })

  await test('S27: iterateUntil returns a function', () => {
    return typeof iterateUntil((n: number) => n + 1, (n: number) => n > 10) === 'function'
  })

  await test('S28: iterateUntil with object state', () => {
    const result = iterateUntil(
      (s: { x: number; count: number }) => ({ x: s.x + s.x, count: s.count + 1 }),
      (s: { x: number }) => s.x >= 1000
    )({ x: 1, count: 0 })
    return result.x === 1024 && result.count === 10
  })

  // ── async variants ─────────────────────────────────────────────────────────

  await test('S29: mapOverAsync basic async transform', async () => {
    const result = await mapOverAsync(async (x: number) => x * 2)([1, 2, 3])
    return deepEqual(result, [2, 4, 6])
  })

  await test('S30: mapOverAsync empty array', async () => {
    const result = await mapOverAsync(async (x: number) => x)([])
    return deepEqual(result, [])
  })

  await test('S31: mapOverAsync sync fn still works', async () => {
    const result = await mapOverAsync((x: number) => x + 1)([10, 20, 30])
    return deepEqual(result, [11, 21, 31])
  })

  await test('S32: filterByAsync async predicate', async () => {
    const result = await filterByAsync(async (x: number) => x > 2)([1, 2, 3, 4])
    return deepEqual(result, [3, 4])
  })

  await test('S33: filterByAsync empty array', async () => {
    const result = await filterByAsync(async (x: number) => x > 0)([])
    return deepEqual(result, [])
  })

  await test('S34: reduceIntoAsync async reducer', async () => {
    const result = await reduceIntoAsync(
      async (acc: number, x: number) => acc + x,
      0
    )([1, 2, 3, 4])
    return result === 10
  })

  await test('S35: reduceIntoAsync empty array → initial', async () => {
    const result = await reduceIntoAsync(
      async (acc: number, x: number) => acc + x,
      99
    )([])
    return result === 99
  })

  await test('S36: async variants return functions', () => {
    return (
      typeof mapOverAsync((x: number) => x) === 'function' &&
      typeof filterByAsync((x: number) => x > 0) === 'function' &&
      typeof reduceIntoAsync((acc: number, x: number) => acc + x, 0) === 'function'
    )
  })

  // Spec S13 to S16: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: the reporting form says how it ended', () => {
    const fin = iterateUntilReport((n: number) => n - 1, (n) => n <= 0, 100)(5)
    const gaveUp = iterateUntilReport((n: number) => n + 1, () => false, 100)(0)
    return fin.state === 0 && fin.done && fin.steps === 5 && gaveUp.state === 100 && !gaveUp.done && gaveUp.steps === 100
  })
  await test('spec S14: a state that already satisfies the condition is not stepped', () => {
    let steps = 0
    return iterateUntil((n: number) => { steps++; return n + 1 }, () => true)(7) === 7 && steps === 0
  })
  await test('spec S15: a limit of zero takes no step, and a limit that is not a number is the default', () => {
    const zero = iterateUntilReport((n: number) => n + 1, () => false, 0)(5)
    const nan = iterateUntilReport((n: number) => n + 1, (n) => n >= 3, NaN)(0)
    return zero.state === 5 && zero.steps === 0 && nan.state === 3 && nan.done
  })
  await test('spec S16: a plain function is waited for, and one that throws gives a rejected promise', async () => {
    const ok = await mapOverAsync((x: number) => Promise.resolve(x + 1))([1, 2])
    let caught = ''
    let thrown = false
    try { await mapOverAsync((_x: number): number => { throw new Error('boom') })([1]).catch((e: Error) => { caught = e.message }) } catch { thrown = true }
    return ok.join(',') === '2,3' && caught === 'boom' && !thrown
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`loop: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else {
    console.log(`❌ ${failed} FAILED`)
    process.exit(1)
  }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
