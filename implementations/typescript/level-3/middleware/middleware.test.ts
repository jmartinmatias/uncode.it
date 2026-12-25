/**
 * Test suite for middleware primitive — Level 3
 * Onion-pattern composable request/response interceptors.
 */

import { middleware, composeMiddleware } from './middleware'

// ─── Custom test runner ───────────────────────────────────────────────────────

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else     { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

// ─── Tests ────────────────────────────────────────────────────────────────────

async function run() {
  // 1. Basic pass-through: single middleware that calls next() and returns result
  await test('basic pass-through returns input as output', async () => {
    const m = middleware<string, string>(async (_input, next) => {
      return next()
    })
    const result = await m.run('hello')
    return result.kind === 'ok' && result.value === 'hello'
  })

  // 2. Modify input before next
  await test('modify input before next()', async () => {
    const m = middleware<string, string>(async (input, next) => {
      return next(input.toUpperCase())
    })
    const result = await m.run('hello')
    return result.kind === 'ok' && result.value === 'HELLO'
  })

  // 3. Modify output after next
  await test('modify output after next()', async () => {
    const m = middleware<number, number>(async (_input, next) => {
      const out = await next()
      return out * 2
    })
    const result = await m.run(5)
    return result.kind === 'ok' && result.value === 10
  })

  // 4. Short-circuit: not calling next() stops the chain
  await test('short-circuit without calling next()', async () => {
    const log: string[] = []
    const m1 = middleware<string, string>(async (_input, _next) => {
      log.push('m1-short')
      return 'short-circuited'
    })
    const m2 = middleware<string, string>(async (_input, next) => {
      log.push('m2')
      return next()
    })
    const chain = composeMiddleware(m1, m2)
    const result = await chain.run('input')
    return result.kind === 'ok' && result.value === 'short-circuited' && log.length === 1 && log[0] === 'm1-short'
  })

  // 5. Compose order: m1 wraps m2 (m1 outermost)
  await test('compose order: m1 is outermost, m2 innermost', async () => {
    const order: number[] = []
    const m1 = middleware<string, string>(async (_input, next) => {
      order.push(1)
      const out = await next()
      order.push(4)
      return out
    })
    const m2 = middleware<string, string>(async (_input, next) => {
      order.push(2)
      const out = await next()
      order.push(3)
      return out
    })
    const chain = composeMiddleware(m1, m2)
    const result = await chain.run('test')
    return result.kind === 'ok' &&
      order[0] === 1 &&
      order[1] === 2 &&
      order[2] === 3 &&
      order[3] === 4
  })

  // 6. .use() appends a handler and works
  await test('compose via .use() — appends handler immutably', async () => {
    const log: string[] = []
    const m1 = middleware<string, string>(async (_input, next) => {
      log.push('first')
      return next()
    })
    const m2 = m1.use(async (_input, next) => {
      log.push('second')
      return next()
    })
    // m1 must still have only one handler (immutability check)
    await m1.run('test')
    const before = log.length // should be 1

    await m2.run('test')
    const after = log.length // should be 1 + 2 = 3

    return before === 1 && after === 3
  })

  // 7. Error propagation: thrown errors are captured as Err
  await test('error in handler captured as Err result', async () => {
    const m = middleware<string, string>(async (_input, _next) => {
      throw new Error('boom')
    })
    const result = await m.run('test')
    return result.kind === 'err' && result.error instanceof Error && result.error.message === 'boom'
  })

  // 8. Error propagation through chain
  await test('error from inner handler propagates through chain', async () => {
    const outer = middleware<string, string>(async (_input, next) => {
      return next()
    })
    const inner = middleware<string, string>(async (_input, _next) => {
      throw new Error('inner-boom')
    })
    const chain = composeMiddleware(outer, inner)
    const result = await chain.run('test')
    return result.kind === 'err' && result.error instanceof Error && result.error.message === 'inner-boom'
  })

  // 9. Immutability of .use()
  await test('immutability: .use() does not mutate original chain', async () => {
    const log: string[] = []
    const original = middleware<string, string>(async (_input, next) => {
      log.push('original')
      return next()
    })
    // Create a new chain — must not change original
    original.use(async (_input, next) => {
      log.push('added')
      return next()
    })

    await original.run('test')
    // If original was mutated, log would have 'original' and 'added'
    return log.length === 1 && log[0] === 'original'
  })

  // 10. compose() instance method
  await test('compose() instance method composes chains', async () => {
    const order: string[] = []
    const m1 = middleware<string, string>(async (_input, next) => {
      order.push('m1-before')
      const out = await next()
      order.push('m1-after')
      return out
    })
    const m2 = middleware<string, string>(async (_input, next) => {
      order.push('m2-before')
      const out = await next()
      order.push('m2-after')
      return out
    })
    const chain = m1.compose(m2)
    await chain.run('test')
    return order[0] === 'm1-before' && order[1] === 'm2-before' && order[2] === 'm2-after' && order[3] === 'm1-after'
  })

  // 11. End-to-end transformation through 3 middlewares
  await test('end-to-end transformation through 3 middlewares', async () => {
    const add1 = middleware<number, number>(async (input, next) => next(input + 1))
    const mul2 = middleware<number, number>(async (input, next) => next(input * 2))
    const sub3 = middleware<number, number>(async (input, next) => next(input - 3))
    const chain = composeMiddleware(add1, mul2, sub3)
    // (5 + 1) * 2 - 3 = 9
    const result = await chain.run(5)
    return result.kind === 'ok' && result.value === 9
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`middleware: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
