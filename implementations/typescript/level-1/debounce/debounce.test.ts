import { debounce } from './index'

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
  await test('S1: debounce returns a function', () => {
    const fn = () => {}
    return typeof debounce(fn, 50) === 'function'
  })

  // S2: Single call fires after delay
  await test('S2: single call fires after delay', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 30)
    d()
    await delay(60)
    return calls === 1
  })

  // S3: Burst of calls — only last fires
  await test('S3: burst of calls — only last fires', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d(); d(); d()
    await delay(100)
    return calls === 1
  })

  // S4: Args from last call are used
  await test('S4: args from last call are used', async () => {
    let received: number[] = []
    const d = debounce((...args: number[]) => { received = args }, 30)
    d(1, 2)
    d(3, 4)
    d(5, 6)
    await delay(60)
    return received[0] === 5 && received[1] === 6
  })

  // S5: Timer resets on each call
  await test('S5: timer resets on each call', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d()
    await delay(30)
    d()
    await delay(30)
    // Still within the second timer window — should not have fired yet
    return calls === 0
  })

  // S6: Fires after quiet period following reset
  await test('S6: fires after quiet period following reset', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d()
    await delay(30)
    d()
    await delay(80)
    return calls === 1
  })

  // S7: .cancel() prevents execution
  await test('S7: .cancel() prevents execution', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d()
    d.cancel()
    await delay(80)
    return calls === 0
  })

  // S8: .flush() fires immediately if pending
  await test('S8: .flush() fires immediately if pending', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 100)
    d()
    d.flush()
    return calls === 1
  })

  // S9: .flush() cancels the timer
  await test('S9: .flush() cancels the timer so fn does not fire again', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d()
    d.flush()
    await delay(80)
    return calls === 1
  })

  // S10: .flush() when no pending — does nothing
  await test('S10: .flush() when not pending does nothing', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d.flush()
    await delay(80)
    return calls === 0
  })

  // S11: Timer is per-instance
  await test('S11: timer is per-instance, not global', async () => {
    let calls1 = 0; let calls2 = 0
    const d1 = debounce(() => { calls1++ }, 30)
    const d2 = debounce(() => { calls2++ }, 30)
    d1(); d2()
    await delay(60)
    return calls1 === 1 && calls2 === 1
  })

  // S12: Multiple bursts — fires once per quiet period
  await test('S12: multiple bursts fire once each', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 40)
    d(); d()          // burst 1
    await delay(80)   // fires once
    d(); d()          // burst 2
    await delay(80)   // fires again
    return calls === 2
  })

  // S13: leading option — fires on first call
  await test('S13: leading option fires on first call', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50, { leading: true })
    d()
    return calls === 1
  })

  // S14: leading option — does not fire at trailing end
  await test('S14: leading option does not fire at trailing end', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50, { leading: true })
    d()
    await delay(80)
    return calls === 1
  })

  // S15: leading option — second burst fires again after quiet
  await test('S15: leading option fires again after quiet period', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50, { leading: true })
    d()              // fires immediately
    await delay(80)  // quiet period passes, resets
    d()              // fires immediately again
    return calls === 2
  })

  // S16: leading option — intermediate calls in burst do not fire
  await test('S16: leading option — intermediate calls in burst do not fire', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50, { leading: true })
    d(); d(); d()
    await delay(80)
    return calls === 1
  })

  // S17: .cancel() on leading debounce prevents cooldown reset
  await test('S17: .cancel() works on leading debounce', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50, { leading: true })
    d()           // fires immediately (calls=1)
    d.cancel()    // cancel the cooldown
    d()           // should fire again immediately since timer was cancelled
    return calls === 2
  })

  // S18: .flush() uses args from last call
  await test('S18: .flush() uses args from last call', async () => {
    let received = 0
    const d = debounce((x: number) => { received = x }, 100)
    d(10)
    d(20)
    d(30)
    d.flush()
    return received === 30
  })

  // S19: Default is trailing (not leading)
  await test('S19: default is trailing — does not fire immediately', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 50)
    d()
    return calls === 0
  })

  // S20: Works with no args
  await test('S20: works with no args', async () => {
    let calls = 0
    const d = debounce(() => { calls++ }, 20)
    d()
    await delay(50)
    return calls === 1
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`debounce: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
