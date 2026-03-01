import { throttle } from './index'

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
  // S1: Returns a function
  await test('S1: throttle returns a function', () => {
    const fn = () => {}
    return typeof throttle(fn, 50) === 'function'
  })

  // S2: First call fires immediately (leading)
  await test('S2: first call fires immediately', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50)
    t()
    return calls === 1
  })

  // S3: Calls within interval are ignored
  await test('S3: subsequent calls within interval are ignored', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50)
    t(); t(); t()
    return calls === 1
  })

  // S4: After interval, next call is allowed
  await test('S4: after interval passes, next call fires', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 30)
    t()
    await delay(60)
    t()
    return calls === 2
  })

  // S5: Args from the call are used
  await test('S5: args from leading call are used', async () => {
    let received: number[] = []
    const t = throttle((...args: number[]) => { received = args }, 50)
    t(1, 2)
    t(3, 4)
    return received[0] === 1 && received[1] === 2
  })

  // S6: Trailing option — fires at end of interval with last args
  await test('S6: trailing — fires at end of interval with last args', async () => {
    let log: number[] = []
    const t = throttle((x: number) => { log.push(x) }, 40, { trailing: true })
    t(1)       // fires leading (x=1)
    t(2)       // queued
    t(3)       // queued, overrides
    await delay(80)
    return log[0] === 1 && log[1] === 3 && log.length === 2
  })

  // S7: Trailing — single call fires leading only (no trailing if nothing queued)
  await test('S7: trailing — single call fires leading only', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 40, { trailing: true })
    t()
    await delay(80)
    return calls === 1
  })

  // S8: Trailing — both leading and trailing fire when calls happen during interval
  await test('S8: trailing — leading fires immediately, trailing fires at end', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 40, { trailing: true })
    t()          // leading fires: calls=1
    await delay(10)
    t()          // queued for trailing
    await delay(70)
    return calls === 2
  })

  // S9: Without trailing, ignored calls produce no trailing fire
  await test('S9: default — no trailing fire after interval', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 30)
    t(); t(); t()
    await delay(70)
    return calls === 1
  })

  // S10: .cancel() cancels pending trailing execution
  await test('S10: .cancel() cancels pending trailing', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50, { trailing: true })
    t()       // leading fires: calls=1
    t()       // queued for trailing
    t.cancel()
    await delay(80)
    return calls === 1
  })

  // S11: .cancel() allows next call to fire immediately
  await test('S11: after .cancel(), next call fires immediately', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50)
    t()          // fires: calls=1
    t.cancel()   // cancels interval
    t()          // fires again: calls=2
    return calls === 2
  })

  // S12: Timer is per-instance
  await test('S12: timer is per-instance', async () => {
    let calls1 = 0; let calls2 = 0
    const t1 = throttle(() => { calls1++ }, 30)
    const t2 = throttle(() => { calls2++ }, 30)
    t1(); t2()
    t1(); t2()
    return calls1 === 1 && calls2 === 1
  })

  // S13: Multiple intervals — fires once per interval
  await test('S13: multiple intervals fire once each', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 30)
    t(); t()           // interval 1: fires once
    await delay(60)
    t(); t()           // interval 2: fires once
    await delay(60)
    return calls === 2
  })

  // S14: Returns void (not a value)
  await test('S14: returns void', () => {
    const t = throttle(() => 42, 50)
    return t() === undefined
  })

  // S15: Trailing with multiple bursts
  await test('S15: trailing with multiple intervals', async () => {
    let log: number[] = []
    const t = throttle((x: number) => { log.push(x) }, 40, { trailing: true })
    t(1); t(2)         // interval 1: leading=1, trailing=2
    await delay(80)
    t(3); t(4)         // interval 2: leading=3, trailing=4
    await delay(80)
    return log.length === 4 && log[0] === 1 && log[1] === 2 && log[2] === 3 && log[3] === 4
  })

  // S16: .cancel() when no pending — does nothing
  await test('S16: .cancel() with nothing pending does nothing', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 30)
    t.cancel()
    t()
    return calls === 1
  })

  // S17: Rapid calls — only first fires per interval
  await test('S17: rapid calls — only first fires per interval', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50)
    for (let i = 0; i < 10; i++) t()
    return calls === 1
  })

  // S18: Works with no args
  await test('S18: works with no args', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 30)
    t()
    await delay(60)
    return calls === 1
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`throttle: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
