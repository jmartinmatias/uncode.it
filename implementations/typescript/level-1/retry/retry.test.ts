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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`retry: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
