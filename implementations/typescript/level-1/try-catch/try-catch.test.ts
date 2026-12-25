import { tryCatch, tryCatchAsync } from './index'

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
  // S1: Returns a function
  await test('S1: tryCatch returns a function', () => {
    const wrapped = tryCatch((x: number) => x * 2, () => 0)
    return typeof wrapped === 'function'
  })

  // S2: Successful fn returns its result
  await test('S2: successful fn returns result directly', () => {
    const wrapped = tryCatch((x: number) => x * 2, () => -1)
    return wrapped(5) === 10
  })

  // S3: Throwing fn calls handler
  await test('S3: throwing fn invokes handler', () => {
    let handlerCalled = false
    const wrapped = tryCatch(
      (_x: number) => { throw new Error('boom') },
      () => { handlerCalled = true; return -1 }
    )
    wrapped(5)
    return handlerCalled
  })

  // S4: Handler return value is returned
  await test('S4: handler return value is returned', () => {
    const wrapped = tryCatch(
      (_x: number) => { throw new Error('fail') },
      () => 99
    )
    return wrapped(1) === 99
  })

  // S5: Handler receives the original error
  await test('S5: handler receives the original error', () => {
    const err = new Error('original')
    let captured: unknown
    const wrapped = tryCatch(
      (_x: number) => { throw err },
      (e) => { captured = e; return 0 }
    )
    wrapped(42)
    return captured === err
  })

  // S6: Handler receives the original input
  await test('S6: handler receives original input', () => {
    let capturedInput: unknown
    const wrapped = tryCatch(
      (x: number) => { throw new Error('fail') },
      (_e, input) => { capturedInput = input; return 0 }
    )
    wrapped(77)
    return capturedInput === 77
  })

  // S7: Handler throwing propagates unhandled
  await test('S7: handler throw propagates unhandled', () => {
    const handlerErr = new Error('handler error')
    const wrapped = tryCatch(
      (_x: number) => { throw new Error('fn error') },
      () => { throw handlerErr }
    )
    try {
      wrapped(1)
      return false
    } catch (e) {
      return e === handlerErr
    }
  })

  // S8: Works with string inputs
  await test('S8: works with string inputs', () => {
    const wrapped = tryCatch(
      (s: string) => s.toUpperCase(),
      () => 'ERROR'
    )
    return wrapped('hello') === 'HELLO'
  })

  // S9: Works when fn throws a string (non-Error)
  await test('S9: fn throwing a string — handler receives it', () => {
    let captured: unknown
    const wrapped = tryCatch(
      (_x: number) => { throw 'string error' },
      (e) => { captured = e; return 0 }
    )
    wrapped(1)
    return captured === 'string error'
  })

  // S10: No side effects when fn succeeds — handler not called
  await test('S10: handler not called when fn succeeds', () => {
    let handlerCalled = false
    const wrapped = tryCatch(
      (x: number) => x + 1,
      () => { handlerCalled = true; return 0 }
    )
    wrapped(5)
    return !handlerCalled
  })

  // S11: Composable — returned fn can be used in a pipe-like fashion
  await test('S11: composable — wrapped fn is pipeable', () => {
    const parse = tryCatch(
      (s: string) => JSON.parse(s),
      () => null
    )
    const stringify = tryCatch(
      (x: unknown) => JSON.stringify(x),
      () => 'error'
    )
    const result = stringify(parse('{"a":1}'))
    return result === '{"a":1}'
  })

  // S12: tryCatchAsync returns a function
  await test('S12: tryCatchAsync returns a function', () => {
    const wrapped = tryCatchAsync(async (x: number) => x, async () => 0)
    return typeof wrapped === 'function'
  })

  // S13: Successful async fn returns result
  await test('S13: tryCatchAsync — successful promise resolves', async () => {
    const wrapped = tryCatchAsync(
      async (x: number) => x * 3,
      async () => -1
    )
    const result = await wrapped(4)
    return result === 12
  })

  // S14: Rejected async fn calls handler
  await test('S14: tryCatchAsync — rejected promise invokes handler', async () => {
    let handlerCalled = false
    const wrapped = tryCatchAsync(
      async (_x: number) => { throw new Error('async fail') },
      async () => { handlerCalled = true; return -1 }
    )
    await wrapped(1)
    return handlerCalled
  })

  // S15: Async handler receives error and original input
  await test('S15: tryCatchAsync — handler receives error and original input', async () => {
    const err = new Error('oops')
    let capturedErr: unknown
    let capturedInput: unknown
    const wrapped = tryCatchAsync(
      async (_x: number) => { throw err },
      async (e, input) => { capturedErr = e; capturedInput = input; return 0 }
    )
    await wrapped(55)
    return capturedErr === err && capturedInput === 55
  })

  // S16: Async handler throwing propagates
  await test('S16: tryCatchAsync — handler throw propagates', async () => {
    const handlerErr = new Error('handler async error')
    const wrapped = tryCatchAsync(
      async (_x: number) => { throw new Error('fn error') },
      async () => { throw handlerErr }
    )
    try {
      await wrapped(1)
      return false
    } catch (e) {
      return e === handlerErr
    }
  })

  // S17: Async — handler not called when fn succeeds
  await test('S17: tryCatchAsync — handler not called when fn succeeds', async () => {
    let handlerCalled = false
    const wrapped = tryCatchAsync(
      async (x: number) => x + 10,
      async () => { handlerCalled = true; return 0 }
    )
    await wrapped(5)
    return !handlerCalled
  })

  // Spec S12 to S14: the rules proved in Lean (23 Nov 2026)
  await test('spec S12: the handler runs once on failure and never on success', () => {
    let handled = 0
    const guarded = tryCatch((x: number) => { if (x < 0) throw new Error('neg'); return x }, () => { handled++; return -1 })
    return guarded(-5) === -1 && handled === 1 && guarded(5) === 5 && handled === 1
  })
  await test('spec S13: a handler that passes the error on changes nothing', () => {
    const boom = new Error('boom')
    try { tryCatch((): number => { throw boom }, (e) => { throw e })(undefined as never); return false }
    catch (e) { return e === boom }
  })
  await test('spec S14: a plain function returning a rejected promise reaches the handler (async)', async () => {
    const fn = (_x: number): Promise<string> => Promise.reject(new Error('down'))
    return (await tryCatchAsync(fn, (_e, _x) => Promise.resolve('handled'))(1)) === 'handled'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`try-catch: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
