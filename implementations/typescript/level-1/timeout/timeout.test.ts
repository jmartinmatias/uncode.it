import { timeout, TimeoutError } from './index'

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

function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function run() {
  // S1: Operation completes before timeout → returns result
  await test('S1: completes before timeout returns result', async () => {
    const result = await timeout(async () => { await delay(10); return 42 }, 200)
    return result === 42
  })

  // S2: Operation times out → throws TimeoutError
  await test('S2: timeout throws TimeoutError', async () => {
    try {
      await timeout(async () => { await delay(500); return 1 }, 50)
      return false
    } catch (e) {
      return e instanceof TimeoutError
    }
  })

  // S3: TimeoutError has correct name
  await test('S3: TimeoutError name is "TimeoutError"', async () => {
    try {
      await timeout(() => delay(500), 50)
      return false
    } catch (e) {
      return (e as TimeoutError).name === 'TimeoutError'
    }
  })

  // S4: onTimeout callback is called when timer fires
  await test('S4: onTimeout called on timeout', async () => {
    let called = false
    try {
      await timeout(async () => { await delay(500); return 1 }, 50, {
        onTimeout: () => { called = true }
      })
    } catch {}
    return called
  })

  // S5: onTimeout is NOT called when operation completes in time
  await test('S5: onTimeout not called on success', async () => {
    let called = false
    await timeout(async () => { await delay(10); return 1 }, 200, {
      onTimeout: () => { called = true }
    })
    await delay(50) // give timer time to fire if it was going to
    return !called
  })

  // S6: ms <= 0 fails immediately with TimeoutError
  await test('S6: ms=0 fails immediately', async () => {
    try {
      await timeout(() => Promise.resolve(1), 0)
      return false
    } catch (e) {
      return e instanceof TimeoutError
    }
  })

  // S7: ms < 0 fails immediately with TimeoutError
  await test('S7: ms=-1 fails immediately', async () => {
    try {
      await timeout(() => Promise.resolve(1), -1)
      return false
    } catch (e) {
      return e instanceof TimeoutError
    }
  })

  // S8: onTimeout called when ms <= 0
  await test('S8: onTimeout called when ms=0', async () => {
    let called = false
    try {
      await timeout(() => Promise.resolve(1), 0, { onTimeout: () => { called = true } })
    } catch {}
    return called
  })

  // S9: Operation's own errors are not suppressed
  await test('S9: operation error propagates', async () => {
    try {
      await timeout(async () => { throw new Error('boom') }, 500)
      return false
    } catch (e) {
      return (e as Error).message === 'boom' && !(e instanceof TimeoutError)
    }
  })

  // S10: Custom error message
  await test('S10: custom message on TimeoutError', async () => {
    try {
      await timeout(async () => { await delay(500); return 1 }, 50, { message: 'too slow' })
      return false
    } catch (e) {
      return e instanceof TimeoutError && (e as TimeoutError).message === 'too slow'
    }
  })

  // S11: Default error message when no custom message
  await test('S11: default timeout message', async () => {
    try {
      await timeout(async () => { await delay(500); return 1 }, 50)
      return false
    } catch (e) {
      return e instanceof TimeoutError && (e as TimeoutError).message === 'Operation timed out'
    }
  })

  // S12: Sync operation that completes fast
  await test('S12: sync operation returns result', async () => {
    const result = await timeout(() => 99, 200)
    return result === 99
  })

  // S13: Composable with retry pattern
  await test('S13: composable with retry', async () => {
    let attempts = 0
    async function retryOnce(fn: () => Promise<number>): Promise<number> {
      try { return await fn() }
      catch { return await fn() }
    }
    const result = await retryOnce(() => {
      attempts++
      if (attempts === 1) return timeout(async () => { await delay(500); return 1 }, 50)
      return timeout(async () => 42, 200)
    })
    return result === 42 && attempts === 2
  })

  // S14: Timer does not leak when operation completes (no unresolved timer)
  await test('S14: no timer leak on success', async () => {
    const start = Date.now()
    await timeout(async () => { await delay(10); return 'done' }, 1000)
    // If timer leaked, the test process would hang — just verify it resolved
    return Date.now() - start < 500
  })

  // S15: TimeoutError is instanceof Error
  await test('S15: TimeoutError is instanceof Error', async () => {
    try {
      await timeout(async () => { await delay(500); return 1 }, 50)
      return false
    } catch (e) {
      return e instanceof Error && e instanceof TimeoutError
    }
  })

  // Spec S11: the limit is a limit
  await test('spec S11: the caller is released at the limit, not when the work ends', async () => {
    const start = Date.now()
    try { await timeout(() => delay(1000), 100); return false }
    catch (e) { return e instanceof TimeoutError && Date.now() - start < 500 }
  })

  // Spec S12: the operation's own timeout error is not renamed
  await test("spec S12: the work's own timeout error comes out unchanged, no cleanup", async () => {
    const own = Object.assign(new Error('socket timed out'), { name: 'TimeoutError', code: 'ETIMEDOUT' })
    let cleaned = false
    try { await timeout(async () => { throw own }, 500, { onTimeout: () => { cleaned = true } }); return false }
    catch (e) { return e === own && !(e instanceof TimeoutError) && !cleaned }
  })

  // Spec S13: a failing onTimeout still ends the call
  await test('spec S13: a cleanup that throws still ends the call', async () => {
    const p = timeout(() => new Promise<never>(() => {}), 50, { onTimeout: () => { throw new Error('cleanup failed') } })
    const r = await Promise.race([p.then(() => 'resolved', (e: Error) => e.message), delay(500).then(() => 'no outcome')])
    return r === 'cleanup failed'
  })

  // A limit longer than one JavaScript timer can hold (2^31 - 1 ms, about 24.8 days) fired after 1 ms.
  for (const ms of [2147483648, 30 * 24 * 3600 * 1000, Number.MAX_SAFE_INTEGER, Infinity]) {
    await test(`a very wide limit takes no answer away (${ms} ms)`, async () =>
      await timeout(async () => { await delay(20); return 7 }, ms) === 7)
  }

  await test('a limit longer than one timer can hold is kept, and Infinity is no limit', async () => {
    const timers = () => process.getActiveResourcesInfo().filter((r) => r === 'Timeout').length
    const before = timers()
    for (const ms of [2147483648, 30 * 86400000, Infinity]) {
      if (await timeout(() => delay(20).then(() => 'ok'), ms) !== 'ok') return false
    }
    const own = await timeout(async () => { throw new Error('own') }, Infinity).catch((e: Error) => e.message)
    return own === 'own' && timers() <= before
  })

  await test('a limit that is not a number fails at once, like 0', async () => {
    let started = false
    const e = await timeout(() => { started = true; return 1 }, NaN).catch((e: unknown) => e)
    return e instanceof TimeoutError && !started
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`timeout: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
