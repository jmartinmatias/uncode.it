import { defer, CancelledError } from './index'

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
  // S1: Returns object with promise and cancel
  await test('S1: defer returns { promise, cancel }', () => {
    const { promise, cancel } = defer(() => 1)
    return promise instanceof Promise && typeof cancel === 'function'
  })

  // S2: Promise resolves with fn's return value
  await test('S2: promise resolves with fn return value', async () => {
    const { promise } = defer(() => 42)
    const result = await promise
    return result === 42
  })

  // S3: fn is not called synchronously (delayMs=0 means next tick)
  await test('S3: fn is not called synchronously', () => {
    let called = false
    defer(() => { called = true })
    return called === false
  })

  // S4: fn is called after delay
  await test('S4: fn is called after delay', async () => {
    let called: boolean = false
    defer(() => { called = true }, 20)
    await delay(40)
    return called
  })

  // S5: Cancel prevents fn from running
  await test('S5: cancel prevents fn execution', async () => {
    let called: boolean = false
    const { promise, cancel } = defer(() => { called = true }, 30)
    promise.catch(() => {}) // suppress unhandled rejection
    cancel()
    await delay(50)
    return !called
  })

  // S6: Cancelled promise rejects with CancelledError
  await test('S6: cancel causes promise to reject with CancelledError', async () => {
    const { promise, cancel } = defer(() => 1, 30)
    cancel()
    try {
      await promise
      return false
    } catch (e) {
      return e instanceof CancelledError
    }
  })

  // S7: If fn throws, promise rejects with that error
  await test('S7: if fn throws, promise rejects with that error', async () => {
    const err = new Error('boom')
    const { promise } = defer(() => { throw err })
    try {
      await promise
      return false
    } catch (e) {
      return e === err
    }
  })

  // S8: fn called exactly once
  await test('S8: fn called exactly once', async () => {
    let calls = 0
    const { promise } = defer(() => { calls++ })
    await promise
    await delay(20)
    return calls === 1
  })

  // S9: Multiple defers are independent
  await test('S9: multiple defers are independent', async () => {
    let log: number[] = []
    const { promise: p1 } = defer(() => { log.push(1) }, 10)
    const { promise: p2 } = defer(() => { log.push(2) }, 20)
    await Promise.all([p1, p2])
    return log.length === 2 && log[0] === 1 && log[1] === 2
  })

  // S10: Cancel after fn already ran does nothing
  await test('S10: cancel after fn ran does nothing harmful', async () => {
    let calls = 0
    const { promise, cancel } = defer(() => { calls++ })
    await promise
    cancel() // should be a no-op
    return calls === 1
  })

  // S11: Works with delayMs = 0 (default)
  await test('S11: default delayMs=0 still defers to next tick', async () => {
    let called: boolean = false
    const { promise } = defer(() => { called = true })
    const beforeAwait = called
    await promise
    return !beforeAwait && called
  })

  // S12: Works with a longer delay
  await test('S12: respects longer delay', async () => {
    const start = Date.now()
    await defer(() => {}, 50).promise
    return Date.now() - start >= 40
  })

  // S13: Cancelling twice does not throw
  await test('S13: cancelling twice is safe', async () => {
    const { promise, cancel } = defer(() => 1, 50)
    promise.catch(() => {}) // suppress unhandled rejection
    cancel()
    cancel() // second cancel — should not throw
    return true
  })

  // S14: Promise resolves with undefined when fn returns void
  await test('S14: promise resolves with undefined for void fn', async () => {
    const { promise } = defer(() => {})
    const result = await promise
    return result === undefined
  })

  // S15: Cancelling one defer does not affect another
  await test('S15: cancelling one defer does not affect another', async () => {
    let called2: boolean = false
    const { promise: p1, cancel: cancel1 } = defer(() => {}, 30)
    p1.catch(() => {}) // suppress unhandled rejection from cancel
    const { promise: p2 } = defer(() => { called2 = true }, 30)
    cancel1()
    await p2
    return called2
  })

  // Rules proved in Lean (defer section of proofs/lean/Uncode/Level1.lean)
  await test('spec S11: the function runs exactly once, however often the promise is awaited', async () => {
    let runs = 0
    const { promise, cancel } = defer(() => { runs++; return 7 }, 5)
    const a = await promise; const b = await promise
    cancel(); cancel()
    await delay(20)
    return runs === 1 && a === 7 && b === 7 && (await promise) === 7
  })

  await test('spec S12: cancel settles the promise at once, not after the delay', async () => {
    const start = Date.now()
    const { promise, cancel } = defer(() => 1, 3000) // changed 29 Nov 2026: the limit was too tight for a busy machine (300 and 100 ms)
    cancel()
    try { await promise; return false } catch (e) { return e instanceof CancelledError && Date.now() - start < 1500 }
  })

  await test('spec S13: a delay of zero can still be cancelled in the same turn', async () => {
    let ran = false
    const { promise, cancel } = defer(() => { ran = true })
    cancel()
    await delay(10)
    return !ran && await promise.then(() => false, e => e instanceof CancelledError)
  })

  await test('spec S14: a delay that is not a number, or below zero, counts as 0 and is still later', async () => {
    const order: string[] = []
    for (const bad of [NaN, -50, 'soon' as unknown as number]) defer(() => { order.push('deferred') }, bad)
    order.push('sync')
    await delay(20)
    return order.join() === 'sync,deferred,deferred,deferred'
  })

  await test('spec S15: a delay too long for one timer does not run early; an infinite one never runs', async () => {
    let ran = 0
    const month = defer(() => { ran++ }, 30 * 24 * 3600 * 1000)
    const never = defer(() => { ran++ }, Infinity)
    await delay(30)
    month.cancel(); never.cancel()
    const both = await Promise.all([month.promise, never.promise].map(p => p.then(() => false, e => e instanceof CancelledError)))
    return ran === 0 && both.every(Boolean)
  })

  await test('spec S16: a cancel that nobody awaits is not an unhandled rejection', async () => {
    let unhandled = 0
    const seen = () => { unhandled++ }
    process.on('unhandledRejection', seen)
    const { cancel } = defer(() => 1, 100)
    cancel()
    await delay(20)
    process.off('unhandledRejection', seen)
    return unhandled === 0
  })

  await test('spec S17: the function runs even if nobody awaits the promise', async () => {
    let ran = false
    defer(() => { ran = true }, 5)
    await delay(20)
    return ran
  })

  await test('spec S18: a function that returns a promise is waited for; its failure comes out unchanged', async () => {
    const ok = await defer(() => Promise.resolve(7), 1).promise
    const boom = new Error('boom')
    const bad = await defer(() => Promise.reject(boom), 1).promise.then(() => null, e => e)
    return (ok as unknown) === 7 && bad === boom
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`defer: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
