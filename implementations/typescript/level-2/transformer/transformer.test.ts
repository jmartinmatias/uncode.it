import { transformer } from './index'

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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`transformer: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
