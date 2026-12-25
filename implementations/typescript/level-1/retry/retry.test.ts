import { retry } from './index'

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
  // S1: Success on first attempt — no retries needed
  await test('S1: success on first attempt', async () => {
    const result = await retry(() => 42, { delayMs: 0 })
    return result === 42
  })

  // S2: Success after one failure
  await test('S2: success after one failure', async () => {
    let calls = 0
    const result = await retry(() => {
      calls++
      if (calls < 2) throw new Error('not yet')
      return 'ok'
    }, { maxAttempts: 3, delayMs: 0 })
    return result === 'ok' && calls === 2
  })

  // S3: Throws after maxAttempts exhausted
  await test('S3: throws after maxAttempts exhausted', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('always fails') }, { maxAttempts: 3, delayMs: 0 })
      return false
    } catch (e) {
      return (e as Error).message === 'always fails' && calls === 3
    }
  })

  // S4: Default maxAttempts is 3
  await test('S4: default maxAttempts is 3', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('fail') }, { delayMs: 0 })
      return false
    } catch {
      return calls === 3
    }
  })

  // S5: shouldRetry returning false stops after first attempt
  await test('S5: shouldRetry=false stops immediately', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('stop') }, {
        maxAttempts: 5,
        delayMs: 0,
        shouldRetry: () => false,
      })
      return false
    } catch (e) {
      return (e as Error).message === 'stop' && calls === 1
    }
  })

  // S6: shouldRetry can inspect error type to stop mid-sequence
  await test('S6: shouldRetry stops on fatal error', async () => {
    let calls = 0
    try {
      await retry(() => {
        calls++
        throw new Error(calls < 2 ? 'retryable' : 'fatal')
      }, {
        maxAttempts: 5,
        delayMs: 0,
        shouldRetry: (err) => (err as Error).message === 'retryable',
      })
      return false
    } catch (e) {
      return (e as Error).message === 'fatal' && calls === 2
    }
  })

  // S7: onRetry fires before each retry (not before first attempt, not after last)
  await test('S7: onRetry fires before each retry', async () => {
    const log: number[] = []
    try {
      await retry(() => { throw new Error('fail') }, {
        maxAttempts: 3,
        delayMs: 0,
        onRetry: (_, attempt) => log.push(attempt),
      })
    } catch {}
    return log.length === 2 && log[0] === 1 && log[1] === 2
  })

  // S8: Last error is thrown (not the first)
  await test('S8: last error is thrown', async () => {
    let n = 0
    try {
      await retry(() => { n++; throw new Error(`error-${n}`) }, { maxAttempts: 3, delayMs: 0 })
      return false
    } catch (e) {
      return (e as Error).message === 'error-3'
    }
  })

  // S9: Async operation (Promise-returning) succeeds
  await test('S9: async operation success', async () => {
    const result = await retry(async () => Promise.resolve('async-result'), { delayMs: 0 })
    return result === 'async-result'
  })

  // S10: Async rejection is retried
  await test('S10: async rejection retried', async () => {
    let calls = 0
    const result = await retry(async () => {
      calls++
      if (calls < 3) return Promise.reject(new Error('async-fail'))
      return 'async-ok'
    }, { maxAttempts: 3, delayMs: 0 })
    return result === 'async-ok' && calls === 3
  })

  // S11: fixed backoff — all 3 attempts run
  await test('S11: fixed backoff runs all attempts', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('fail') }, {
        maxAttempts: 3, delayMs: 0, backoff: 'fixed',
      })
    } catch {}
    return calls === 3
  })

  // S12: linear backoff — all attempts run
  await test('S12: linear backoff runs all attempts', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('fail') }, {
        maxAttempts: 3, delayMs: 0, backoff: 'linear',
      })
    } catch {}
    return calls === 3
  })

  // S13: exponential backoff (default) — all attempts run
  await test('S13: exponential backoff runs all attempts', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('fail') }, {
        maxAttempts: 4, delayMs: 0, backoff: 'exponential',
      })
    } catch {}
    return calls === 4
  })

  // S14: maxAttempts=1 means no retry, throws immediately
  await test('S14: maxAttempts=1 no retry', async () => {
    let calls = 0
    try {
      await retry(() => { calls++; throw new Error('fail') }, { maxAttempts: 1, delayMs: 0 })
      return false
    } catch {
      return calls === 1
    }
  })

  // S15: Non-Error thrown values are rethrown
  await test('S15: non-Error thrown value rethrown', async () => {
    try {
      await retry(() => { throw 'string-error' }, { maxAttempts: 2, delayMs: 0 })
      return false
    } catch (e) {
      return e === 'string-error'
    }
  })

  // S16: shouldRetry receives (error, attempt) with correct attempt numbers
  await test('S16: shouldRetry receives correct attempt numbers', async () => {
    const seen: number[] = []
    try {
      await retry(() => { throw new Error('fail') }, {
        maxAttempts: 3,
        delayMs: 0,
        shouldRetry: (_, attempt) => { seen.push(attempt); return true },
      })
    } catch {}
    return seen.length === 2 && seen[0] === 1 && seen[1] === 2
  })

  // S17: Returns immediately on success — no extra calls
  await test('S17: no extra calls after success', async () => {
    let calls = 0
    await retry(() => { calls++; return 'done' }, { maxAttempts: 5, delayMs: 0 })
    return calls === 1
  })

  // S18: onRetry not called when shouldRetry returns false
  await test('S18: onRetry not called when shouldRetry=false', async () => {
    let retryCalls = 0
    try {
      await retry(() => { throw new Error('stop') }, {
        maxAttempts: 3,
        delayMs: 0,
        shouldRetry: () => false,
        onRetry: () => { retryCalls++ },
      })
    } catch {}
    return retryCalls === 0
  })

  // S19: Correct result returned from operation (not wrapped)
  await test('S19: returns raw operation result', async () => {
    const obj = { x: 1, y: 2 }
    const result = await retry(() => obj, { delayMs: 0 })
    return result === obj
  })

  // S20: Success on the very last allowed attempt
  await test('S20: success on last attempt', async () => {
    let calls = 0
    const result = await retry(() => {
      calls++
      if (calls < 3) throw new Error('not yet')
      return 'finally'
    }, { maxAttempts: 3, delayMs: 0 })
    return result === 'finally' && calls === 3
  })

  // Spec S4 (corrected 23 Nov 2026): the waits are base, 2 base, 4 base, and none after the last attempt
  await test('spec S4: exponential waits are 40, 80, 160 for base 40', async () => {
    const at: number[] = []
    const start = Date.now()
    try { await retry(() => { at.push(Date.now()); throw new Error('x') }, { maxAttempts: 4, delayMs: 40, backoff: 'exponential' }) } catch { /* expected */ }
    const waits = at.slice(1).map((t, i) => t - at[i])
    const near = (got: number, want: number) => got >= want - 5 && got < want + 35
    return at.length === 4 && near(waits[0], 40) && near(waits[1], 80) && near(waits[2], 160) && Date.now() - at[3] < 30 && start <= at[0]
  })

  // Spec S13: at least one attempt is always made
  await test('spec S13: maxAttempts 0, negative or NaN still runs the operation', async () => {
    let ok = true
    for (const maxAttempts of [0, -3, NaN]) {
      let calls = 0
      ok = ok && (await retry(() => { calls++; return 'ran' }, { maxAttempts })) === 'ran' && calls === 1
      const boom = new Error('boom')
      try { await retry(() => { throw boom }, { maxAttempts, delayMs: 0 }); ok = false } catch (e) { ok = ok && e === boom }
    }
    return ok
  })

  // Spec S14: waits and callbacks are one fewer than attempts
  await test('spec S14: 4 attempts mean 3 onRetry calls, numbered 1 to 3', async () => {
    let calls = 0
    const seen: number[] = []
    try { await retry(() => { calls++; throw new Error('x') }, { maxAttempts: 4, delayMs: 0, onRetry: (_e, n) => { seen.push(n) } }) } catch { /* expected */ }
    return calls === 4 && seen.join(',') === '1,2,3'
  })

  // Spec S16: a negative delay never hides the error
  await test('spec S16: a negative delay means no delay and the error is the operation\'s', async () => {
    let calls = 0
    try { await retry(() => { calls++; throw new Error('boom') }, { maxAttempts: 2, delayMs: -5 }); return false }
    catch (e) { return calls === 2 && (e as Error).message === 'boom' }
  })

  // SPEC.md since 25 Dec 2026: TypeScript makes at most 50 attempts, whatever the limit
  await test('a limit above 50 counts as 50, and the error is that of the 50th attempt', async () => {
    let calls = 0
    try { await retry(() => { calls++; throw new Error(`e${calls}`) }, { maxAttempts: 60, delayMs: 0 }); return false }
    catch (e) { return calls === 50 && (e as Error).message === 'e50' }
  })

  // Fault found on 25 Dec 2026 by scripts/retry_diff.py: one timer holds about 24.8 days, a longer wait was 1 ms
  await test('a wait of 30 days, then 60, is waited in full, in slices one timer can hold', async () => {
    const day = 24 * 60 * 60 * 1000
    const real = globalThis.setTimeout
    const slices: number[][] = []
    let calls = 0
    globalThis.setTimeout = ((fn: () => void, ms: number) => { slices[calls - 1].push(ms); return real(fn, 0) }) as unknown as typeof setTimeout
    try {
      await retry(() => { calls++; slices.push([]); throw new Error('x') }, { maxAttempts: 3, delayMs: 30 * day })
    } catch { /* expected */ } finally { globalThis.setTimeout = real }
    const total = (xs: number[]): number => xs.reduce((a, b) => a + b, 0)
    return calls === 3 && slices.flat().every((ms) => ms <= 2147483647)
      && total(slices[0]) === 30 * day && total(slices[1]) === 60 * day && slices[2].length === 0
  })

  await test('a delay longer than one timer can hold is waited in full; an endless one never ends', async () => {
    let calls = 0
    const boom = () => { calls++; throw new Error('boom') }
    // A clock of our own: every timer is written down and comes back at once.
    const real = globalThis.setTimeout
    const asked: number[] = []
    globalThis.setTimeout = ((fn: () => void, ms: number) => { asked.push(ms); queueMicrotask(fn); return 0 }) as unknown as typeof setTimeout
    try { await retry(boom, { maxAttempts: 2, delayMs: 30 * 86400000 }) } catch { /* boom */ } finally { globalThis.setTimeout = real }
    const inFull = calls === 2 && asked.every((ms) => ms <= 2147483647) && asked.reduce((a, b) => a + b, 0) === 30 * 86400000
    calls = 0
    const first = await Promise.race([
      retry(boom, { maxAttempts: 3, delayMs: Infinity }).then(() => 'ended', () => 'ended'),
      new Promise((r) => setTimeout(() => r('waiting'), 40)),
    ])
    return inFull && first === 'waiting' && calls === 1
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`retry: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
