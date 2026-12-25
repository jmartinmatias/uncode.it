import { split, splitAsync } from './index'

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

function arraysEqual<T>(a: T[], b: T[]): boolean {
  if (a.length !== b.length) return false
  return a.every((v, i) => v === b[i])
}

async function run() {
  // S1: Basic fan-out to two functions
  await test('S1: fan-out to two functions', () => {
    const result = split((x: number) => x * 2, (x: number) => x + 10)(5)
    return arraysEqual(result as number[], [10, 15])
  })

  // S2: All functions receive the same input
  await test('S2: all functions receive same input', () => {
    const received: number[] = []
    split(
      (x: number) => { received.push(x); return x },
      (x: number) => { received.push(x); return x },
      (x: number) => { received.push(x); return x }
    )(42)
    return arraysEqual(received, [42, 42, 42])
  })

  // S3: Returns array ordered by function index
  await test('S3: results ordered by function index', () => {
    const result = split(
      (x: number) => x + 1,
      (x: number) => x + 2,
      (x: number) => x + 3
    )(0)
    return arraysEqual(result as number[], [1, 2, 3])
  })

  // S4: Empty split returns empty array
  await test('S4: empty split → empty array', () => {
    const result = split()(42)
    return Array.isArray(result) && result.length === 0
  })

  // S5: Single function returns [fn(input)]
  await test('S5: single function → [fn(input)]', () => {
    const result = split((x: number) => x * 3)(7)
    return arraysEqual(result as number[], [21])
  })

  // S6: Returns a function (curried)
  await test('S6: returns a function', () =>
    typeof split((x: number) => x) === 'function')

  // S7: If any function throws, split throws
  await test('S7: fn throws → split throws', () => {
    try {
      split(
        (x: number) => x,
        (_x: number) => { throw new Error('boom') },
        (x: number) => x
      )(1)
      return false
    } catch (e) {
      return (e as Error).message === 'boom'
    }
  })

  // S8: Does not mutate input between calls
  await test('S8: does not mutate input', () => {
    const input = { value: 42 }
    split(
      (o: { value: number }) => { return { ...o, extra: 1 } },
      (o: { value: number }) => { return { ...o, extra: 2 } }
    )(input)
    return input.value === 42 && !('extra' in input)
  })

  // S9: Works with string input
  await test('S9: string input', () => {
    const result = split(
      (s: string) => s.toUpperCase(),
      (s: string) => s.length,
      (s: string) => s.split('').reverse().join('')
    )('hello')
    return result[0] === 'HELLO' && result[1] === 5 && result[2] === 'olleh'
  })

  // S10: Composable — split result pipeable
  await test('S10: composable', () => {
    const broadcast = split((x: number) => x * 2, (x: number) => x + 100)
    const r1 = broadcast(10)
    const r2 = broadcast(20)
    return arraysEqual(r1 as number[], [20, 110]) && arraysEqual(r2 as number[], [40, 120])
  })

  // S11: splitAsync basic
  await test('S11: splitAsync basic', async () => {
    const result = await splitAsync(
      async (x: number) => x * 2,
      async (x: number) => x + 10
    )(5)
    return arraysEqual(result as number[], [10, 15])
  })

  // S12: splitAsync runs concurrently, preserves order
  await test('S12: splitAsync preserves order', async () => {
    const result = await splitAsync(
      (x: number) => new Promise<number>(res => setTimeout(() => res(x + 100), 50)),
      (x: number) => new Promise<number>(res => setTimeout(() => res(x + 200), 10)),
      (x: number) => new Promise<number>(res => setTimeout(() => res(x + 300), 30))
    )(1)
    return arraysEqual(result as number[], [101, 201, 301])
  })

  // S13: splitAsync with sync functions
  await test('S13: splitAsync accepts sync fns', async () => {
    const result = await splitAsync(
      (x: number) => x * 3,
      (x: number) => x - 1
    )(9)
    return arraysEqual(result as number[], [27, 8])
  })

  // S14: splitAsync empty
  await test('S14: splitAsync empty → empty array', async () => {
    const result = await splitAsync()(42)
    return Array.isArray(result) && result.length === 0
  })

  // S15: splitAsync propagates errors
  await test('S15: splitAsync error propagates', async () => {
    try {
      await splitAsync(
        async (x: number) => x,
        async (_x: number) => { throw new Error('async fail') }
      )(1)
      return false
    } catch (e) {
      return (e as Error).message === 'async fail'
    }
  })

  // S16: Different result types per branch
  await test('S16: different result types per branch', () => {
    const result = split(
      (x: number) => x > 0,
      (x: number) => String(x),
      (x: number) => x * x
    )(4)
    return result[0] === true && result[1] === '4' && result[2] === 16
  })

  // S17: Many functions
  await test('S17: many functions', () => {
    const fns = Array.from({ length: 10 }, (_, i) => (x: number) => x + i)
    const result = split(...fns)(0)
    return arraysEqual(result as number[], [0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
  })

  // S18: Nested split
  await test('S18: nested split', () => {
    const inner = split((x: number) => x * 2, (x: number) => x * 3)
    const outer = split(inner, (x: number) => x + 1)
    const result = outer(5)
    return Array.isArray(result[0]) &&
      arraysEqual(result[0] as number[], [10, 15]) &&
      result[1] === 6
  })

  // S19: Input is array
  await test('S19: array input', () => {
    const result = split(
      (arr: number[]) => arr.length,
      (arr: number[]) => arr[0],
      (arr: number[]) => arr.reduce((a, b) => a + b, 0)
    )([1, 2, 3, 4])
    return result[0] === 4 && result[1] === 1 && result[2] === 10
  })

  // S20: splitAsync concurrent — faster than sequential
  await test('S20: splitAsync concurrent execution', async () => {
    // Changed 29 Nov 2026: this timed the run (under 120 ms), which a busy machine can miss. Now
    // each function waits until all three have started: one after the other never gets there.
    let started = 0
    const all = (v: number) => (_x: number) => new Promise<number>((res, rej) => {
      started++
      const t0 = Date.now()
      const poll = () => started === 3 ? res(v) : Date.now() - t0 > 5000 ? rej(new Error('ran alone')) : setTimeout(poll, 1)
      poll()
    })
    const got = await splitAsync(all(1), all(2), all(3))(0)
    return got.join() === '1,2,3'
  })

  // Spec S12 to S15: the rules proved in Lean (23 Nov 2026)
  await test('spec S12: when a function fails, the ones after it are not run', () => {
    const calls = [0, 0, 0]
    const f = (i: number, fail: boolean) => (_x: number) => { calls[i]++; if (fail) throw new Error('f' + i); return i }
    try { split(f(0, false), f(1, true), f(2, false))(1); return false }
    catch (e) { return (e as Error).message === 'f1' && calls.join(',') === '1,1,0' }
  })
  await test('spec S13: a plain function that throws gives a rejected promise', async () => {
    let thrown = false
    let caught = ''
    try {
      await splitAsync((x: number) => x, (_x: number) => { throw new Error('boom') })(1).catch((e: Error) => { caught = e.message })
    } catch { thrown = true }
    return !thrown && caught === 'boom'
  })
  await test('spec S14: a plain function that returns a promise is waited for', async () => {
    const r = await splitAsync((x: number) => Promise.resolve(x + 1), (x: number) => x * 2)(1)
    return r.length === 2 && r[0] === 2 && r[1] === 2
  })
  await test('spec S15: two lists of functions, one after the other', () => {
    const f = (x: number) => x + 1, g = (x: number) => x * 3, h = (x: number) => x - 2
    return JSON.stringify(split(f, g, h)(5)) === JSON.stringify([...split(f, g)(5), ...split(h)(5)])
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`split: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
