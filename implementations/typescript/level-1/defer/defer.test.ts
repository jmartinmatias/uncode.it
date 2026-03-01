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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`defer: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
