import { race } from './index'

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

function delay(ms: number) {
  return new Promise<void>(resolve => setTimeout(resolve, ms))
}

async function run() {
  // S1: Returns a function (composable)
  await test('S1: returns a function', () => {
    const fn = (_x: number) => Promise.resolve(1)
    return typeof race(fn) === 'function'
  })

  // S2: Single function — works like calling directly
  await test('S2: single function works like direct call', async () => {
    const fn = async (x: number) => x * 2
    const result = await race(fn)(21)
    return result === 42
  })

  // S3: Fastest resolver wins
  await test('S3: fastest resolver wins', async () => {
    const fn1 = async (x: number) => { await delay(80); return x + 1 }
    const fn2 = async (x: number) => { await delay(10); return x + 2 }
    const result = await race(fn1, fn2)(10)
    return result === 12
  })

  // S4: All functions receive same input
  await test('S4: all functions receive same input', async () => {
    const seen: number[] = []
    const fn1 = async (x: number) => { seen.push(x); await delay(80); return x }
    const fn2 = async (x: number) => { seen.push(x); await delay(10); return x }
    await race(fn1, fn2)(99)
    return seen.length === 2 && seen.every(v => v === 99)
  })

  // S5: Empty race rejects with TypeError
  await test('S5: empty race rejects with TypeError', async () => {
    try {
      await race<number, number>()(5)
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S6: First to settle as rejection — race rejects
  await test('S6: first settler rejects — race rejects', async () => {
    const fn1 = async (_x: number): Promise<number> => { await delay(10); throw new Error('fast-fail') }
    const fn2 = async (x: number) => { await delay(80); return x }
    try {
      await race(fn1, fn2)(1)
      return false
    } catch (e) {
      return (e as Error).message === 'fast-fail'
    }
  })

  // S7: Remaining functions continue executing after winner
  await test('S7: remaining functions continue executing', async () => {
    const completed: number[] = []
    const fn1 = async (x: number) => { await delay(10); completed.push(1); return x }
    const fn2 = async (x: number) => { await delay(80); completed.push(2); return x }
    await race(fn1, fn2)(1)
    await delay(100)
    return completed.includes(1) && completed.includes(2)
  })

  // S8: Winner is first to resolve, not first started
  await test('S8: winner is first to resolve, not first started', async () => {
    const fn1 = async (_x: number) => { await delay(100); return 'slow' }
    const fn2 = async (_x: number) => { await delay(5); return 'fast' }
    const result = await race(fn1, fn2)(0)
    return result === 'fast'
  })

  // S9: Three functions, middle one fastest
  await test('S9: three functions, middle wins', async () => {
    const fn1 = async (_x: number) => { await delay(60); return 'slow' }
    const fn2 = async (_x: number) => { await delay(10); return 'fastest' }
    const fn3 = async (_x: number) => { await delay(30); return 'medium' }
    const result = await race(fn1, fn2, fn3)(0)
    return result === 'fastest'
  })

  // S10: Works with sync functions
  await test('S10: works with sync functions', async () => {
    const fn1 = (_x: number) => 'sync-result'
    const result = await race(fn1)(5)
    return result === 'sync-result'
  })

  // S11: Works with object input
  await test('S11: works with object input', async () => {
    const input = { value: 42 }
    const fn = async (o: typeof input) => o.value * 2
    const result = await race(fn)(input)
    return result === 84
  })

  // S12: Sync function that throws rejects the race
  await test('S12: sync throw rejects race', async () => {
    const fn1 = (_x: number): number => { throw new Error('sync-throw') }
    const fn2 = async (x: number) => { await delay(50); return x }
    try {
      await race(fn1, fn2)(1)
      return false
    } catch (e) {
      return (e as Error).message === 'sync-throw'
    }
  })

  // S13: race.settled — ignores rejections, resolves with first success
  await test('S13: race.settled ignores rejection, takes first success', async () => {
    const fn1 = async (_x: number): Promise<string> => { await delay(10); throw new Error('fast-fail') }
    const fn2 = async (_x: number) => { await delay(50); return 'success' }
    const result = await race.settled(fn1, fn2)(1)
    return result === 'success'
  })

  // S14: race.settled — fastest resolver wins when all succeed
  await test('S14: race.settled fastest resolver wins', async () => {
    const fn1 = async (_x: number) => { await delay(60); return 'slow' }
    const fn2 = async (_x: number) => { await delay(10); return 'winner' }
    const result = await race.settled(fn1, fn2)(1)
    return result === 'winner'
  })

  // S15: race.settled — all reject → rejects
  await test('S15: race.settled all reject → rejects', async () => {
    const fn1 = async (_x: number): Promise<string> => { throw new Error('err1') }
    const fn2 = async (_x: number): Promise<string> => { throw new Error('err2') }
    try {
      await race.settled(fn1, fn2)(1)
      return false
    } catch (e) {
      return e instanceof Error
    }
  })

  // S16: race.settled empty → rejects with TypeError
  await test('S16: race.settled empty → rejects with TypeError', async () => {
    try {
      await race.settled<number, string>()(1)
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S17: race.settled single success
  await test('S17: race.settled single function', async () => {
    const fn = async (_x: number) => 'only'
    const result = await race.settled(fn)(1)
    return result === 'only'
  })

  // S18: race functions all start — not sequentially
  await test('S18: all functions start concurrently', async () => {
    const starts: number[] = []
    const fn1 = async (_x: number) => { starts.push(Date.now()); await delay(50); return 'a' }
    const fn2 = async (_x: number) => { starts.push(Date.now()); await delay(50); return 'b' }
    const fn3 = async (_x: number) => { starts.push(Date.now()); await delay(10); return 'c' }
    await race(fn1, fn2, fn3)(0)
    // All three should have started before the winner resolved (~10ms)
    return starts.length === 3
  })

  // Spec S11 to S14: the rules proved in Lean (23 Nov 2026)
  const wait = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))
  await test('spec S11: settled, all fail: the last failure to arrive comes out, as it is', async () => {
    const late = new Error('A')
    try {
      await race.settled(async (_x: number): Promise<string> => { await wait(30); throw late }, async (_x: number): Promise<string> => { await wait(5); throw new Error('B') })(1)
      return false
    } catch (e) { return e === late }
  })
  await test('spec S12: settled does not stop at an early failure', async () => {
    const r = await race.settled(
      async (_x: number): Promise<string> => { await wait(5); throw new Error('early') },
      async (_x: number) => { await wait(30); return 'ok' },
      async (_x: number): Promise<string> => { await wait(50); throw new Error('late') })(1)
    return r === 'ok'
  })
  await test('spec S13: a plain function that returns a promise is waited for', async () => {
    const slow = (_x: number) => wait(40).then(() => 'slow')
    const fast = (_x: number) => wait(5).then(() => 'fast')
    return (await race(slow, fast)(1)) === 'fast'
  })
  await test('spec S14: no success and one that never finishes: settled never ends', async () => {
    const pending = race.settled((_x: number) => new Promise<string>(() => {}), async (_x: number): Promise<string> => { await wait(5); throw new Error('x') })(1)
    const r = await Promise.race([pending.then(() => 'ended', () => 'ended'), wait(100).then(() => 'still waiting')])
    return r === 'still waiting'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`race: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
