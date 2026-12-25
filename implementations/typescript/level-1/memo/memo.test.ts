import { memo, memoAsync } from './index'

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

async function run() {
  // S1: First call computes and caches result
  await test('S1: first call computes result', () => {
    let calls = 0
    const fn = (x: number) => { calls++; return x * 2 }
    const memoFn = memo(fn)
    const result = memoFn(5)
    return result === 10 && calls === 1
  })

  // S2: Second call with same input returns cached — fn not called again
  await test('S2: second call with same input uses cache', () => {
    let calls = 0
    const fn = (x: number) => { calls++; return x * 2 }
    const memoFn = memo(fn)
    memoFn(5)
    const result = memoFn(5)
    return result === 10 && calls === 1
  })

  // S3: Different inputs computed separately
  await test('S3: different inputs computed separately', () => {
    let calls = 0
    const fn = (x: number) => { calls++; return x * 2 }
    const memoFn = memo(fn)
    const r1 = memoFn(3)
    const r2 = memoFn(7)
    return r1 === 6 && r2 === 14 && calls === 2
  })

  // S4: Multiple calls — only first misses cache
  await test('S4: multiple calls, only first is a miss', () => {
    let calls = 0
    const fn = (x: string) => { calls++; return x.toUpperCase() }
    const memoFn = memo(fn)
    memoFn('hello')
    memoFn('hello')
    memoFn('hello')
    return calls === 1
  })

  // S5: Returns a function (composable)
  await test('S5: memo returns a function', () => {
    const memoFn = memo((x: number) => x)
    return typeof memoFn === 'function'
  })

  // S6: Cache is per-instance, not global
  await test('S6: cache is per-instance, not global', () => {
    let calls1 = 0; let calls2 = 0
    const m1 = memo((x: number) => { calls1++; return x })
    const m2 = memo((x: number) => { calls2++; return x })
    m1(1); m2(1)
    m1(1); m2(1)
    return calls1 === 1 && calls2 === 1
  })

  // S7: .cache property is a Map with cached entries
  await test('S7: .cache property holds cached entries', () => {
    const memoFn = memo((x: number) => x * 2)
    memoFn(4)
    memoFn(5)
    return memoFn.cache.size === 2
  })

  // S8: .clear() empties the cache
  await test('S8: .clear() empties the cache', () => {
    let calls = 0
    const memoFn = memo((x: number) => { calls++; return x })
    memoFn(1)
    memoFn.clear()
    memoFn(1)
    return calls === 2 && memoFn.cache.size === 1
  })

  // S9: Default keyFn uses JSON.stringify
  await test('S9: default keyFn is JSON.stringify', () => {
    let calls = 0
    const memoFn = memo((o: { id: number }) => { calls++; return o.id })
    memoFn({ id: 1 })
    memoFn({ id: 1 })
    return calls === 1
  })

  // S10: Custom keyFn controls cache identity
  await test('S10: custom keyFn controls cache identity', () => {
    let calls = 0
    const memoFn = memo(
      (o: { id: number; name: string }) => { calls++; return o.id },
      (o) => String(o.id)
    )
    memoFn({ id: 1, name: 'Alice' })
    memoFn({ id: 1, name: 'Bob' }) // same id → cache hit
    return calls === 1
  })

  // S11: Custom keyFn distinguishes different cache keys
  await test('S11: custom keyFn distinguishes different keys', () => {
    let calls = 0
    const memoFn = memo(
      (o: { id: number }) => { calls++; return o.id },
      (o) => String(o.id)
    )
    memoFn({ id: 1 })
    memoFn({ id: 2 })
    return calls === 2
  })

  // S12: Side effects only on cache miss
  await test('S12: side effects only on cache miss', () => {
    const effects: number[] = []
    const memoFn = memo((x: number) => { effects.push(x); return x })
    memoFn(10)
    memoFn(10)
    memoFn(20)
    memoFn(20)
    return effects.length === 2 && effects[0] === 10 && effects[1] === 20
  })

  // S13: Works with object inputs via JSON.stringify
  await test('S13: works with object inputs (JSON.stringify key)', () => {
    let calls = 0
    const memoFn = memo((o: { a: number; b: string }) => { calls++; return `${o.a}-${o.b}` })
    const r1 = memoFn({ a: 1, b: 'x' })
    const r2 = memoFn({ a: 1, b: 'x' })
    return r1 === '1-x' && r2 === '1-x' && calls === 1
  })

  // S14: maxSize — evicts oldest when exceeded
  await test('S14: maxSize evicts oldest entry (LRU)', () => {
    let calls = 0
    const memoFn = memo((x: number) => { calls++; return x * 2 }, { maxSize: 2 })
    memoFn(1) // cache: {1→2}
    memoFn(2) // cache: {1→2, 2→4}
    memoFn(3) // evicts 1, cache: {2→4, 3→6}
    calls = 0
    memoFn(2) // cache hit
    memoFn(3) // cache hit
    memoFn(1) // cache miss — was evicted
    return calls === 1
  })

  // S15: maxSize — cache respects size limit
  await test('S15: maxSize — cache never exceeds maxSize', () => {
    const memoFn = memo((x: number) => x, { maxSize: 3 })
    memoFn(1); memoFn(2); memoFn(3); memoFn(4); memoFn(5)
    return memoFn.cache.size === 3
  })

  // S16: options object with keyFn
  await test('S16: options object accepts keyFn', () => {
    let calls = 0
    const memoFn = memo(
      (o: { id: number }) => { calls++; return o.id },
      { keyFn: (o) => String(o.id) }
    )
    memoFn({ id: 42 })
    memoFn({ id: 42 })
    return calls === 1
  })

  // S17: Cached value is the same reference
  await test('S17: cached value is the same reference', () => {
    const obj = { x: 1 }
    const memoFn = memo((_: null) => obj)
    const r1 = memoFn(null)
    const r2 = memoFn(null)
    return r1 === r2 && r1 === obj
  })

  // S18: memoAsync — first call awaits and caches resolved value
  await test('S18: memoAsync caches resolved value', async () => {
    let calls = 0
    const memoFn = memoAsync(async (x: number) => { calls++; return x * 2 })
    const result = await memoFn(5)
    return result === 10 && calls === 1
  })

  // S19: memoAsync — cache hit on second call
  await test('S19: memoAsync cache hit on second call', async () => {
    let calls = 0
    const memoFn = memoAsync(async (x: number) => { calls++; return x * 3 })
    await memoFn(4)
    const result = await memoFn(4)
    return result === 12 && calls === 1
  })

  // S20: memoAsync — different inputs computed separately
  await test('S20: memoAsync computes different inputs separately', async () => {
    let calls = 0
    const memoFn = memoAsync(async (x: number) => { calls++; return x + 1 })
    const r1 = await memoFn(1)
    const r2 = await memoFn(2)
    return r1 === 2 && r2 === 3 && calls === 2
  })

  // S21: memoAsync — caches resolved value, not the promise itself
  await test('S21: memoAsync caches the resolved value, not the promise', async () => {
    const memoFn = memoAsync(async (x: number) => x * 5)
    await memoFn(3)
    const cached = memoFn.cache.get(JSON.stringify(3))
    return cached === 15
  })

  // S22: memoAsync — .clear() resets async cache
  await test('S22: memoAsync .clear() resets cache', async () => {
    let calls = 0
    const memoFn = memoAsync(async (x: number) => { calls++; return x })
    await memoFn(1)
    memoFn.clear()
    await memoFn(1)
    return calls === 2
  })

  // S23: memoAsync — custom keyFn
  await test('S23: memoAsync supports custom keyFn', async () => {
    let calls = 0
    const memoFn = memoAsync(
      async (o: { id: number }) => { calls++; return o.id },
      (o) => String(o.id)
    )
    await memoFn({ id: 7 })
    await memoFn({ id: 7 })
    return calls === 1
  })

  // S24: memoAsync — maxSize eviction
  await test('S24: memoAsync maxSize evicts oldest', async () => {
    let calls = 0
    const memoFn = memoAsync(async (x: number) => { calls++; return x }, { maxSize: 2 })
    await memoFn(1); await memoFn(2); await memoFn(3) // evicts 1, cache: {2,3}
    calls = 0
    await memoFn(2) // hit
    await memoFn(3) // hit
    await memoFn(1) // miss — was evicted
    return calls === 1
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`memo: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
