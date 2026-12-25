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

  // Until 24 Nov 2026 this test expected cancel to reopen the gate (two firings inside one
  // interval). The spec says cancel drops the waiting trailing call; Python and Go agreed.
  await test('S11: .cancel() does not reopen the gate; the next call inside the interval is still ignored', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 50)
    t()          // fires: calls=1
    t.cancel()
    t()          // still inside the interval
    const inside = calls
    await delay(70)
    t()          // the interval is over
    return inside === 1 && calls === 2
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
    // 100, not 80: the trailing firing at 40 opens an interval that lasts until 80, so a
    // call at exactly 80 sat on the edge and failed about one run in six.
    await delay(100)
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

  // Rules proved in Lean (throttle section of proofs/lean/Uncode/Level1.lean)
  await test('spec S9: zero interval, every call fires', () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 0)
    t(); t(); t()
    return calls === 3
  })

  await test('spec S10: leading off, trailing on, skips the first and fires the last', async () => {
    const calls: number[] = []
    const t = throttle((x: number) => { calls.push(x) }, 40, { leading: false, trailing: true })
    t(1); t(2); t(3)
    const atOnce = calls.length
    await delay(70)
    return atOnce === 0 && calls.join() === '3'
  })

  await test('spec S11: two firings are never closer than the interval, in any mode', async () => {
    for (const options of [{}, { trailing: true }, { leading: false, trailing: true }]) {
      const stamps: number[] = []
      const t = throttle(() => { stamps.push(performance.now()) }, 30, options)
      for (let i = 0; i < 40; i++) {
        t()
        // Changed 29 Nov 2026: a cancel every 7 calls (about 28 ms) came before a 30 ms trailing firing
        // could, so with leading off a firing got through only when the 4 ms waits ran long; on a busy
        // machine only one did ("only 1 firing(s) with {leading:false,trailing:true}"). Every 20 calls
        // (about 80 ms) still mixes cancels in and leaves room to fire.
        if (i % 20 === 0) t.cancel()
        await delay(4)
      }
      await delay(50)
      // When it fails, say what was seen (it failed while four test groups ran at once; the cause was
      // the cancel cadence above, found 29 Nov 2026).
      if (stamps.length < 2) { console.log(`   only ${stamps.length} firing(s) with ${JSON.stringify(options)}`); return false }
      for (let i = 1; i < stamps.length; i++) {
        // Half a millisecond allowed (29 Nov 2026): the throttle reads the clock and then calls fn, which
        // reads it again for its stamp, so two stamps can be a few microseconds closer than the
        // interval the throttle kept (29.98 ms was seen). A firing a whole step early would still fail.
        if (stamps[i] - stamps[i - 1] < 29.5) {
          console.log(`   firings ${(stamps[i] - stamps[i - 1]).toFixed(2)} ms apart with ${JSON.stringify(options)}: ${stamps.map((s) => (s - stamps[0]).toFixed(1)).join(' ')}`)
          return false
        }
      }
    }
    return true
  })

  await test('spec S12: the trailing firing starts the next interval', async () => {
    const calls: number[] = []
    const t = throttle((x: number) => { calls.push(x) }, 40, { trailing: true })
    t(1); t(2)
    await delay(50)   // 2 has fired at the end of the interval
    t(3)              // inside the interval that firing opened
    const now = calls.join()
    await delay(60)
    return now === '1,2' && calls.join() === '1,2,3'
  })

  await test('spec S13: it never fires more often than it was called', async () => {
    let fired = 0; let called = 0
    const t = throttle(() => { fired++ }, 5, { trailing: true })
    for (let i = 0; i < 20; i++) {
      t(); called++
      if (i % 4 === 0) await delay(7)
    }
    await delay(20)
    return fired <= called && fired > 0
  })

  await test('spec S14: an interval that is not a number, or below zero, counts as 0', () => {
    let calls = 0
    for (const bad of [NaN, -50, 'soon' as unknown as number]) {
      const t = throttle(() => { calls++ }, bad)
      t(); t()
    }
    return calls === 6
  })

  await test('spec S15: an interval too long for one timer still holds; an infinite one lets one call through', async () => {
    let month = 0; let ever = 0; const last: number[] = []
    const m = throttle(() => { month++ }, 30 * 24 * 3600 * 1000)
    const e = throttle(() => { ever++ }, Infinity)
    const tr = throttle((x: number) => { last.push(x) }, 30 * 24 * 3600 * 1000, { trailing: true })
    m(); e(); tr(1); tr(2)
    await delay(30)
    m(); e()
    tr.cancel()
    return month === 1 && ever === 1 && last.join() === '1'
  })

  await test('spec S16: a function that throws still closes the gate', () => {
    let runs = 0
    const t = throttle(() => { runs++; throw new Error('boom') }, 50)
    try { t() } catch { /* the caller sees the error */ }
    t()
    return runs === 1
  })

  await test('spec S17: with both options off nothing fires', async () => {
    let calls = 0
    const t = throttle(() => { calls++ }, 10, { leading: false })
    t(); t()
    await delay(30)
    return calls === 0
  })

  // Found 25 Dec 2026 by scripts/throttle_diff.py. When the timer is late, the call that finds the
  // waiting call "waits in the interval that firing opens" (SPEC.md). It began to wait only after the
  // waiting call had run, so a throw there lost it, and it came after what the function did as it ran.
  for (const [does, want] of [['throws', '1,2,3'], ['calls again', '1,2,4'], ['cancels', '1,2']]) {
    await test(`spec: a late timer, and the waiting call ${does} as it runs: ${want}`, async () => {
      const calls: number[] = []
      const t = throttle((x: number) => {
        calls.push(x)
        if (x !== 2) return
        if (does === 'throws') throw new Error('boom')
        if (does === 'calls again') t(4)
        if (does === 'cancels') t.cancel()
      }, 20, { trailing: true })
      t(1); t(2)
      const end = performance.now() + 25
      while (performance.now() < end) { /* the interval ends, and no timer can run */ }
      try { t(3) } catch { /* the error of call 2 */ }
      const now = calls.join()
      await delay(60)
      return now === '1,2' && calls.join() === want
    })
  }

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`throttle: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
