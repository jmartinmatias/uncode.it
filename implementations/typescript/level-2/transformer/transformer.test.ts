import { transformer, parallel } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else     { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

function deepEqual(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b)
}

// Simple pipe helper (mirrors Level 1 pipe)
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function pipe<T>(...fns: Array<(arg: any) => any>): (input: T) => any {
  return (input: T) => fns.reduce((acc, fn) => fn(acc), input)
}

async function run() {
  // S1: Simple map
  await test('S1: simple map', () => {
    const t = transformer<number, number[]>().map((x: number) => x * 2).build()
    return deepEqual(t([1, 2, 3]), [2, 4, 6])
  })

  // S2: Map then filter
  await test('S2: map then filter', () => {
    const t = transformer<number, number[]>().map((x: number) => x * 2).filter((x: number) => x > 4).build()
    return deepEqual(t([1, 2, 3]), [6])
  })

  // S3: Full ETL — filter → map → reduce
  await test('S3: full ETL (filter + map + reduce)', () => {
    const t = transformer<number, number>()
      .filter((x: number) => x > 0)
      .map((x: number) => x * 10)
      .reduce((a: number, x: number) => a + x, 0)
      .build()
    return t([-1, 2, 3]) === 50
  })

  // S4: Tap for side-effects on the full array
  await test('S4: tap receives current full array', () => {
    const log: number[] = []
    // tap receives the array at that pipeline step; x.length = 3 for [1,2,3]
    const t = transformer<number, number[]>()
      .tap((x: unknown) => log.push((x as unknown[]).length))
      .map((x: number) => x * 2)
      .build()
    t([1, 2, 3])
    return deepEqual(log, [3])
  })

  // S5: Empty transformer is identity
  await test('S5: empty transformer is identity', () => {
    const t = transformer<number, number[]>().build()
    return deepEqual(t([1, 2, 3]), [1, 2, 3])
  })

  // S6: Built result is a function
  await test('S6: build() returns a function', () => {
    return typeof transformer<number, number[]>().map((x: number) => x).build() === 'function'
  })

  // S7: Composable in pipe
  await test('S7: composable in pipe', () => {
    const t = pipe(
      transformer<number, number[]>().filter((x: number) => x > 1).build(),
      (arr: number[]) => arr.length,
    )
    return t([1, 2, 3]) === 2
  })

  // S8: Immutable builder — .map() on t1 doesn't affect t2, which adds .filter()
  await test('S8: immutable builder', () => {
    const t1 = transformer<number, number[]>().map((x: number) => x + 1)
    const t2 = t1.filter((x: number) => x > 2)
    return (
      deepEqual(t1.build()([1, 2, 3]), [2, 3, 4]) &&
      deepEqual(t2.build()([1, 2, 3]), [3, 4])
    )
  })

  // S9: Multiple maps compose sequentially
  await test('S9: multiple maps compose', () => {
    const t = transformer<number, number[]>()
      .map((x: number) => x + 1)
      .map((x: number) => x * 2)
      .build()
    return deepEqual(t([1, 2]), [4, 6])
  })

  // S10: Filter then reduce
  await test('S10: filter then reduce', () => {
    const t = transformer<number, number>()
      .filter((x: number) => x % 2 === 0)
      .reduce((a: number, x: number) => a + x, 0)
      .build()
    return t([1, 2, 3, 4]) === 6
  })

  // S11: Tap does not alter the pipeline value
  await test('S11: tap does not alter pipeline value', () => {
    const t = transformer<number, number[]>()
      .tap(() => { /* no-op */ })
      .map((x: number) => x * 3)
      .build()
    return deepEqual(t([1, 2]), [3, 6])
  })

  // S12: Empty input array
  await test('S12: empty input array', () => {
    const t = transformer<number, number[]>()
      .map((x: number) => x * 2)
      .filter((x: number) => x > 0)
      .build()
    return deepEqual(t([]), [])
  })

  // S13: Tap called once with intermediate state
  await test('S13: tap called once with current state after filter', () => {
    const snapshots: unknown[] = []
    const t = transformer<number, number[]>()
      .filter((x: number) => x > 1)
      .tap((x: unknown) => snapshots.push(x))
      .map((x: number) => x * 10)
      .build()
    t([0, 1, 2, 3])
    // after filter: [2, 3] → tap receives [2, 3]
    return deepEqual(snapshots, [[2, 3]])
  })

  // S14: Reduce to non-array — returns scalar
  await test('S14: reduce produces scalar result', () => {
    const t = transformer<number, number>()
      .reduce((acc: number, x: number) => acc * x, 1)
      .build()
    return t([1, 2, 3, 4]) === 24
  })

  // S15: Multiple builders from same root are independent
  await test('S15: multiple builders from same root are independent', () => {
    const root = transformer<number, number[]>().map((x: number) => x + 10)
    const a = root.filter((x: number) => x < 13).build()
    const b = root.filter((x: number) => x > 13).build()
    return deepEqual(a([1, 2, 3, 4, 5]), [11, 12]) &&
           deepEqual(b([1, 2, 3, 4, 5]), [14, 15])
  })

  // ── Rules proved in Lean (transformer section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
  const data = [5, -2, 8, 0, 3, -7]
  const f = (x: number) => x + 1, g = (x: number) => x * 2, p = (x: number) => x > 0, q = (x: number) => x % 2 === 0
  await test('R1: no steps is identity; steps chain; adding a step does not change the steps before it', () => {
    const first = transformer<number>().map(f).filter(p)
    const joined = first.map(g).build()(data)
    return same(transformer<number>().build()(data), data) && same(joined, transformer<number>().map(g).build()(first.build()(data)))
      && same(first.build()(data), [6, 9, 1, 4])
  })
  await test('R2: two maps are one; two filters are one; map then filter is filter on the changed value then map', () => {
    return same(transformer<number>().map(f).map(g).build()(data), transformer<number>().map(x => g(f(x))).build()(data))
      && same(transformer<number>().filter(p).filter(q).build()(data), transformer<number>().filter(x => p(x) && q(x)).build()(data))
      && same(transformer<number>().map(f).filter(p).build()(data), transformer<number>().filter(x => p(f(x))).map(f).build()(data))
  })
  await test('R3: a tap changes nothing and sees the items at its place', () => {
    const seen: number[][] = []
    const withTap = transformer<number>().map(f).tap(a => { seen.push([...(a as number[])]) }).filter(p).build()(data)
    return same(withTap, transformer<number>().map(f).filter(p).build()(data)) && same(seen, [data.map(f)])
  })
  await test('R4: a tap that writes cannot change the result or the caller\'s input', () => {
    const input = [3, 1, 2]
    const out = transformer<number>().tap(a => { (a as number[]).sort(); (a as number[]).push(99) }).map(g).tap(a => { (a as number[])[0] = -1 }).build()(input)
    return same(input, [3, 1, 2]) && same(out, [6, 2, 4])
  })
  await test('R5: no step adds items; map then reduce is one reduce', () => {
    const sum = (a: number, x: number) => a + x
    return transformer<number>().map(f).filter(p).filter(q).build()(data).length <= data.length
      && transformer<number>().map(g).reduce(sum, 0).build()(data) === data.reduce((a, x) => a + g(x), 0)
  })

  // ── parallel (added 24 Nov 2026): several items at once, with a limit.
  const wait = (ms: number) => new Promise<void>(r => setTimeout(r, ms))
  await test('P1: results come back in the order of the items, whichever finished first', async () => {
    const out = await parallel([5, 1, 4, 2, 3], async x => { await wait(x * 3); return x * 10 }, 3)
    return same(out, [50, 10, 40, 20, 30]) && same(await parallel([], async (x: number) => x, 2), [])
      && same(await parallel([1, 2, 3], x => x + 1, 2), [2, 3, 4])
  })
  await test('P2: never more at once than allowed', async () => {
    for (const limit of [1, 2, 3, 5]) {
      let running = 0, most = 0
      await parallel(Array.from({ length: 12 }, (_, i) => i), async x => { running++; most = Math.max(most, running); await wait(4); running--; return x }, limit)
      if (most > limit || most < 1) return false
    }
    return true
  })
  await test('P3: with any limit the result is the plain map', async () => {
    const items = Array.from({ length: 17 }, (_, i) => i)
    for (const limit of [1, 2, 4, 17, 100, Infinity]) {
      if (!same(await parallel(items, async x => x * x, limit), items.map(x => x * x))) return false
    }
    return true
  })
  await test('P4: the first failure rejects and no item is started after it', async () => {
    const started: number[] = []
    let error: unknown
    try {
      // The failing item fails at once and the others take a while, so whatever the machine's
      // load, nothing after the first two or three can have been started.
      await parallel([0, 1, 2, 3, 4, 5, 6, 7], async x => { started.push(x); if (x === 1) throw new Error('boom'); await wait(15); return x }, 2)
    } catch (e) { error = e }
    await wait(40)
    return (error as Error).message === 'boom' && started.length <= 3 && !started.includes(7)
  })
  await test('P5: a limit that is not a whole number of 1 or more is refused', async () => {
    for (const bad of [0, -1, 1.5, NaN]) {
      try { await parallel([1], x => x, bad); return false } catch (e) { if (!(e instanceof RangeError)) return false }
    }
    return true
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`transformer: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
