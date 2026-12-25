import { tap, tapAsync } from './index'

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
  // S1: Returns the original value unchanged
  await test('S1: returns original value', () => {
    const result = tap((x: number) => x * 2)(42)
    return result === 42
  })

  // S2: Calls fn exactly once
  await test('S2: calls fn exactly once', () => {
    let count = 0
    tap((_x: number) => { count++ })(5)
    return count === 1
  })

  // S3: fn's return value is ignored
  await test('S3: fn return value ignored', () => {
    const result = tap((_x: string) => 'ignored')('hello')
    return result === 'hello'
  })

  // S4: Returns a function (curried/composable)
  await test('S4: tap returns a function', () =>
    typeof tap((x: number) => x) === 'function')

  // S5: fn receives the correct value
  await test('S5: fn receives correct value', () => {
    let received: number | undefined
    tap((x: number) => { received = x })(99)
    return received === 99
  })

  // S6: Does not mutate the original value
  await test('S6: does not mutate original value', () => {
    const input = { value: 42 }
    const result = tap((o: { value: number }) => {
      // Attempt mutation inside fn — but result should still be original ref
      return { ...o, extra: 1 }
    })(input)
    return result === input && result.value === 42
  })

  // S7: If fn throws, tap throws
  await test('S7: fn throws → tap throws', () => {
    try {
      tap((_x: number) => { throw new Error('side-effect fail') })(1)
      return false
    } catch (e) {
      return (e as Error).message === 'side-effect fail'
    }
  })

  // S8: Works with string input
  await test('S8: string input passes through', () => {
    const log: string[] = []
    const result = tap((s: string) => log.push(s))('world')
    return result === 'world' && log[0] === 'world'
  })

  // S9: Works with array input
  await test('S9: array input passes through', () => {
    const seen: number[][] = []
    const arr = [1, 2, 3]
    const result = tap((a: number[]) => seen.push(a))(arr)
    return result === arr && seen[0] === arr
  })

  // S10: Composable — reusable tapper
  await test('S10: composable across multiple calls', () => {
    const log: number[] = []
    const logger = tap((x: number) => log.push(x))
    logger(1)
    logger(2)
    logger(3)
    return log[0] === 1 && log[1] === 2 && log[2] === 3
  })

  // S11: tapAsync returns original value
  await test('S11: tapAsync returns original value', async () => {
    const result = await tapAsync(async (_x: number) => 'ignored')(42)
    return result === 42
  })

  // S12: tapAsync awaits fn before returning
  await test('S12: tapAsync awaits fn', async () => {
    const log: string[] = []
    await tapAsync(async (_x: number) => {
      await new Promise<void>(res => setTimeout(res, 10))
      log.push('done')
    })(5)
    return log[0] === 'done'
  })

  // S13: tapAsync calls fn exactly once
  await test('S13: tapAsync calls fn exactly once', async () => {
    let count = 0
    await tapAsync(async (_x: number) => { count++ })(7)
    return count === 1
  })

  // S14: tapAsync fn receives correct value
  await test('S14: tapAsync fn receives correct value', async () => {
    let received: string | undefined
    await tapAsync(async (s: string) => { received = s })('test')
    return received === 'test'
  })

  // S15: tapAsync propagates errors from fn
  await test('S15: tapAsync fn throws → tapAsync throws', async () => {
    try {
      await tapAsync(async (_x: number) => { throw new Error('async fail') })(1)
      return false
    } catch (e) {
      return (e as Error).message === 'async fail'
    }
  })

  // S16: tapAsync with sync fn (treated as resolved)
  await test('S16: tapAsync with sync fn', async () => {
    let seen: number | undefined
    const result = await tapAsync((x: number) => { seen = x })(100)
    return result === 100 && seen === 100
  })

  // S17: tap with null/undefined values
  await test('S17: tap with null input', () => {
    let seen: null | undefined
    const result = tap((x: null) => { seen = x })(null)
    return result === null && seen === null
  })

  // S18: tap does not prevent fn side effects
  await test('S18: side effects actually execute', () => {
    const log: string[] = []
    tap((_x: number) => log.push('effect'))(0)
    return log.length === 1 && log[0] === 'effect'
  })

  // S19: tapAsync composable
  await test('S19: tapAsync composable', async () => {
    const log: number[] = []
    const logger = tapAsync(async (x: number) => { log.push(x) })
    await logger(10)
    await logger(20)
    return log[0] === 10 && log[1] === 20
  })

  // S20: tap with boolean input
  await test('S20: boolean input passes through', () => {
    let seen: boolean | undefined
    const result = tap((b: boolean) => { seen = b })(true)
    return result === true && seen === true
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`tap: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
