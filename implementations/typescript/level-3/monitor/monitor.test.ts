/**
 * Test suite for monitor primitive — Level 3
 * Poll-based system observer with threshold alerting.
 */

import { monitor } from './monitor'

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

// Helper: wait for a short duration
function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

// ─── Tests ────────────────────────────────────────────────────────────────────

async function run() {
  // 1. check() — one-shot manual check returns Ok reading
  await test('check() returns Ok with reading value', async () => {
    const mon = monitor(() => 42)
    const result = await mon.check()
    return result.kind === 'ok' && (result as any).value.value === 42
  })

  // 2. check() — one-shot captures timestamp
  await test('check() reading has timestamp', async () => {
    const before = Date.now()
    const mon = monitor(() => 'hello')
    const result = await mon.check()
    const after = Date.now()
    if (result.kind === 'err') return false
    const reading = (result as any).value
    return reading.timestamp >= before && reading.timestamp <= after
  })

  // 3. history() — readings accumulate
  await test('history() accumulates readings', async () => {
    const mon = monitor(() => 1)
    await mon.check()
    await mon.check()
    await mon.check()
    return mon.history().length === 3
  })

  // 4. history(n) — returns last n
  await test('history(n) returns last n readings', async () => {
    const mon = monitor(() => 1)
    for (let i = 0; i < 10; i++) await mon.check()
    return mon.history(3).length === 3
  })

  // 5. status() — healthy when no thresholds breached
  await test('status() is healthy when no thresholds', async () => {
    const mon = monitor(() => 5)
    await mon.check()
    return mon.status() === 'healthy'
  })

  // 6. Threshold breach emits 'alert' event
  await test('threshold breach emits alert event', async () => {
    const alerts: unknown[] = []
    const mon = monitor(() => 100, {
      thresholds: {
        high: { check: (v) => (v as number) > 50, severity: 'critical' },
      },
      cooldownMs: 0,
    })
    mon.on('alert', (a) => alerts.push(a))
    await mon.check()
    return alerts.length === 1 && (alerts[0] as any).name === 'high'
  })

  // 7. Recovery emits 'recovery' event
  await test('recovery emits recovery event when threshold passes again', async () => {
    let value = 100
    const alerts: unknown[] = []
    const recoveries: unknown[] = []
    const mon = monitor(() => value, {
      thresholds: {
        high: { check: (v) => (v as number) > 50, severity: 'critical' },
      },
      cooldownMs: 0,
    })
    mon.on('alert', (a) => alerts.push(a))
    mon.on('recovery', (r) => recoveries.push(r))

    await mon.check() // breaches threshold
    value = 10        // now below threshold
    await mon.check() // recovers

    return alerts.length === 1 && recoveries.length === 1
  })

  // 8. Cooldown: same alert not re-emitted within cooldownMs
  await test('cooldown suppresses duplicate alerts', async () => {
    const alerts: unknown[] = []
    const mon = monitor(() => 100, {
      thresholds: {
        high: { check: (v) => (v as number) > 50, severity: 'warning' },
      },
      cooldownMs: 10_000, // 10 second cooldown
    })
    mon.on('alert', (a) => alerts.push(a))

    await mon.check() // first breach — alert emitted
    await mon.check() // still breached — within cooldown, no re-emit
    await mon.check() // still within cooldown

    return alerts.length === 1
  })

  // 9a. status() reflects warning threshold as degraded
  await test('status() returns degraded for warning threshold', async () => {
    const mon = monitor(() => 100, {
      thresholds: {
        warn: { check: (v) => (v as number) > 50, severity: 'warning' },
      },
      cooldownMs: 0,
    })
    await mon.check()
    return mon.status() === 'degraded'
  })

  // 9b. status() reflects critical threshold
  await test('status() returns critical for critical threshold', async () => {
    const mon = monitor(() => 100, {
      thresholds: {
        crit: { check: (v) => (v as number) > 50, severity: 'critical' },
      },
      cooldownMs: 0,
    })
    await mon.check()
    return mon.status() === 'critical'
  })

  // 10. start() / stop() — polling emits readings automatically
  await test('start() begins polling, stop() halts it', async () => {
    const readings: unknown[] = []
    const mon = monitor(() => Math.random(), {
      intervalMs: 20,
    })
    mon.on('reading', (r) => readings.push(r))

    mon.start()
    await delay(70)
    mon.stop()
    const countAfterStop = readings.length

    await delay(50)
    // No more readings added after stop
    return countAfterStop >= 2 && readings.length === countAfterStop
  })

  // 11. Error in probeFn handled: emits 'error', returns Err result
  await test('error in probeFn captured as Err and emits error event', async () => {
    const errors: unknown[] = []
    const mon = monitor(() => {
      throw new Error('probe-failed')
    })
    mon.on('error', (e) => errors.push(e))
    const result = await mon.check()
    return result.kind === 'err' && errors.length === 1 &&
      (result as any).error.message === 'probe-failed'
  })

  // 12. 'reading' event emitted on each check()
  await test('reading event emitted on each check', async () => {
    const readings: unknown[] = []
    const mon = monitor(() => 42)
    mon.on('reading', (r) => readings.push(r))
    await mon.check()
    await mon.check()
    return readings.length === 2
  })

  // 13. on() returns an unsubscribe function
  await test('on() returns unsubscribe that stops receiving events', async () => {
    const readings: unknown[] = []
    const mon = monitor(() => 99)
    const unsub = mon.on('reading', (r) => readings.push(r))
    await mon.check() // should emit
    unsub()
    await mon.check() // should not emit
    return readings.length === 1
  })

  // 14. windowSize respected — history trimmed
  await test('windowSize trims history to specified length', async () => {
    const mon = monitor(() => 1, { windowSize: 5 })
    for (let i = 0; i < 10; i++) await mon.check()
    return mon.history().length === 5
  })

  // 15. start() called twice doesn't create duplicate intervals
  await test('calling start() twice does not double polling', async () => {
    const readings: unknown[] = []
    const mon = monitor(() => 1, { intervalMs: 20 })
    mon.on('reading', (r) => readings.push(r))
    mon.start()
    mon.start() // second call should be no-op
    await delay(55)
    mon.stop()
    // If double-polling, we'd get ~6 readings; with single polling ~2-3
    return readings.length <= 4
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`monitor: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
