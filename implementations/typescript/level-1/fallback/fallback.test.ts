import { fallback, fallbackAsync } from './index'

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
  // S1: First function succeeds — others never called
  await test('S1: first function succeeds, others not called', () => {
    let calls = 0
    const fn1 = (_x: number) => { calls++; return 'primary' }
    const fn2 = (_x: number) => { calls++; return 'secondary' }
    const result = fallback(fn1, fn2)(42)
    return result === 'primary' && calls === 1
  })

  // S2: First fails, second succeeds
  await test('S2: first fails, second succeeds', () => {
    const fn1 = (_x: number): string => { throw new Error('fn1 failed') }
    const fn2 = (_x: number) => 'fallback'
    const result = fallback(fn1, fn2)(42)
    return result === 'fallback'
  })

  // S3: All fail — throws last error
  await test('S3: all fail — throws last error', () => {
    const fn1 = (_x: number): string => { throw new Error('error-1') }
    const fn2 = (_x: number): string => { throw new Error('error-2') }
    const fn3 = (_x: number): string => { throw new Error('error-3') }
    try {
      fallback(fn1, fn2, fn3)(1)
      return false
    } catch (e) {
      return (e as Error).message === 'error-3'
    }
  })

  // S4: Single function — works like calling directly
  await test('S4: single function works like direct call', () => {
    const fn = (x: number) => x * 2
    const result = fallback(fn)(21)
    return result === 42
  })

  // S5: Empty fallback — throws TypeError
  await test('S5: empty fallback throws TypeError', () => {
    try {
      fallback<number, string>()
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S6: Last error thrown, not first
  await test('S6: last error is thrown, not first', () => {
    const fn1 = (_x: string): number => { throw new Error('first') }
    const fn2 = (_x: string): number => { throw new Error('middle') }
    const fn3 = (_x: string): number => { throw new Error('last') }
    try {
      fallback(fn1, fn2, fn3)('input')
      return false
    } catch (e) {
      return (e as Error).message === 'last'
    }
  })

  // S7: Returns a function (composable)
  await test('S7: fallback returns a function', () => {
    const fn = (_x: number) => 1
    return typeof fallback(fn) === 'function'
  })

  // S8: Input passed unchanged to each tried function
  await test('S8: same input passed to each function', () => {
    const seen: number[] = []
    const fn1 = (x: number): string => { seen.push(x); throw new Error('fail') }
    const fn2 = (x: number) => { seen.push(x); return 'ok' }
    fallback(fn1, fn2)(99)
    return seen[0] === 99 && seen[1] === 99
  })

  // S9: First succeeds — correct value returned
  await test('S9: correct result returned from first fn', () => {
    const obj = { x: 1 }
    const result = fallback((_: null) => obj)(null)
    return result === obj
  })

  // S10: Second function gets the original input
  await test('S10: second fn receives original input', () => {
    let received: string | undefined
    const fn1 = (_x: string): number => { throw new Error('fail') }
    const fn2 = (x: string): number => { received = x; return 1 }
    fallback(fn1, fn2)('hello')
    return received === 'hello'
  })

  // S11: Works with string input/output
  await test('S11: works with string input', () => {
    const fn1 = (_x: string): string => { throw new Error('fail') }
    const fn2 = (x: string) => x.toUpperCase()
    const result = fallback(fn1, fn2)('world')
    return result === 'WORLD'
  })

  // S12: Works with object input
  await test('S12: works with object input', () => {
    const input = { id: 1, name: 'test' }
    const fn = (o: typeof input) => o.name
    const result = fallback(fn)(input)
    return result === 'test'
  })

  // S13: Three functions, third succeeds
  await test('S13: three functions, third succeeds', () => {
    let calls = 0
    const fn1 = (_x: number): string => { calls++; throw new Error('fn1') }
    const fn2 = (_x: number): string => { calls++; throw new Error('fn2') }
    const fn3 = (_x: number): string => { calls++; return 'third' }
    const result = fallback(fn1, fn2, fn3)(0)
    return result === 'third' && calls === 3
  })

  // S14: Three functions all fail — last error
  await test('S14: three all fail, last error thrown', () => {
    const fn1 = (_x: number): string => { throw new Error('A') }
    const fn2 = (_x: number): string => { throw new Error('B') }
    const fn3 = (_x: number): string => { throw new Error('C') }
    try {
      fallback(fn1, fn2, fn3)(1)
      return false
    } catch (e) {
      return (e as Error).message === 'C'
    }
  })

  // S15: Non-Error thrown values propagate
  await test('S15: non-Error thrown values propagate', () => {
    const fn1 = (_x: number): number => { throw 'string-error' }
    const fn2 = (_x: number): number => { throw 42 }
    try {
      fallback(fn1, fn2)(1)
      return false
    } catch (e) {
      return e === 42
    }
  })

  // S16: fallbackAsync — first succeeds
  await test('S16: fallbackAsync first succeeds', async () => {
    let calls = 0
    const fn1 = async (_x: number) => { calls++; return 'async-primary' }
    const fn2 = async (_x: number) => { calls++; return 'async-secondary' }
    const result = await fallbackAsync(fn1, fn2)(1)
    return result === 'async-primary' && calls === 1
  })

  // S17: fallbackAsync — first fails, second succeeds
  await test('S17: fallbackAsync first fails, second succeeds', async () => {
    const fn1 = async (_x: number): Promise<string> => { throw new Error('async-fail') }
    const fn2 = async (_x: number) => 'async-fallback'
    const result = await fallbackAsync(fn1, fn2)(1)
    return result === 'async-fallback'
  })

  // S18: fallbackAsync — all fail, throws last error
  await test('S18: fallbackAsync all fail, throws last error', async () => {
    const fn1 = async (_x: number): Promise<string> => { throw new Error('async-1') }
    const fn2 = async (_x: number): Promise<string> => { throw new Error('async-2') }
    try {
      await fallbackAsync(fn1, fn2)(1)
      return false
    } catch (e) {
      return (e as Error).message === 'async-2'
    }
  })

  // S19: fallbackAsync empty — throws TypeError
  await test('S19: fallbackAsync empty throws TypeError', () => {
    try {
      fallbackAsync<number, string>()
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S20: fallbackAsync — mixed sync/async functions
  await test('S20: fallbackAsync handles mixed sync and async fns', async () => {
    const fn1 = (_x: number): string => { throw new Error('sync-fail') }
    const fn2 = async (_x: number) => 'async-result'
    const result = await fallbackAsync(fn1, fn2)(5)
    return result === 'async-result'
  })

  // Spec S13 to S15: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: each function at most once, in order, none after the first success', () => {
    const calls = [0, 0, 0, 0]
    const f = (i: number, ok: boolean) => (x: string) => { calls[i]++; if (!ok) throw new Error('e' + i); return x + i }
    return fallback(f(0, false), f(1, false), f(2, true), f(3, true))('v') === 'v2' && calls.join(',') === '1,1,1,0'
  })
  await test('spec S14: an empty, zero or false result is a success', () => {
    let ran = false
    const backup = () => { ran = true; return 'backup' as unknown }
    return fallback<number, unknown>(() => undefined, backup)(1) === undefined
      && fallback<number, unknown>(() => 0, backup)(1) === 0
      && fallback<number, unknown>(() => false, backup)(1) === false && !ran
  })
  await test('spec S15: a plain function that returns a rejected promise moves on (async)', async () => {
    const primary = (_x: number): Promise<string> => Promise.reject(new Error('down'))
    return (await fallbackAsync(primary, (_x: number) => Promise.resolve('backup'))(1)) === 'backup'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`fallback: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
