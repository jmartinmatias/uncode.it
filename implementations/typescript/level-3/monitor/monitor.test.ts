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

  // Found while writing the monitor's rules (29 Nov 2026, BUGS rows 227-235).
  await test('the first alert is sent whatever the clock reads', async () => {
    const m = monitor(() => 9, { now: () => 10, cooldownMs: 1000, thresholds: { hi: { check: (v) => (v as number) > 5, severity: 'critical' } } })
    let alerts = 0; m.on('alert', () => { alerts++ })
    await m.check()
    return alerts === 1
  })

  await test('a failed probe is an unhealthy reading, until the next good one', async () => {
    let up = false
    const m = monitor(() => { if (!up) throw new Error('down'); return 1 })
    const r = await m.check()
    const kept = m.history().length === 1 && m.history()[0].error !== undefined
    const critical = m.status() === 'critical'
    up = true; await m.check()
    return r.kind === 'err' && kept && critical && m.status() === 'healthy'
  })

  await test('history of 0 or less is empty', async () => {
    const m = monitor(() => 1); await m.check(); await m.check()
    return m.history(0).length === 0 && m.history(-1).length === 0 && m.history(1).length === 1
  })

  await test('a check that throws is not breached, is reported, and the others still run', async () => {
    let other = 0; const errors: Error[] = []
    const m = monitor(() => 1, { thresholds: {
      bad: { check: () => { throw new Error('bad check') }, severity: 'critical' },
      ok: { check: () => { other++; return false }, severity: 'warning' },
    } })
    m.on('error', (e) => { errors.push(e) })
    const r = await m.check()
    return r.kind === 'ok' && other === 1 && errors.length === 1 && m.status() === 'healthy'
  })

  // 6 Dec 2026: a check that threw counted as not breached, so a breached threshold sent 'recovery'
  // and the status went back to healthy because the check itself had broken.
  await test('a check that starts throwing while breached leaves the threshold as it was', async () => {
    let value: unknown = 95; const seen: string[] = []
    const high = (v: unknown): boolean => { if (typeof v !== 'number') throw new TypeError('not a number'); return v > 90 }
    const m = monitor(() => value, { cooldownMs: 0, thresholds: {
      high: { check: high, severity: 'critical' },
      low: { check: (v) => v === 'oops', severity: 'warning' },
    } })
    m.on('alert', (a) => { seen.push('alert ' + a.name) })
    m.on('recovery', (a) => { seen.push('recovery ' + a.name) })
    m.on('error', () => { seen.push('error') })
    await m.check()
    const first = seen.join() === 'alert high' && m.status() === 'critical'
    value = 'oops'; await m.check()
    const held = seen.join() === 'alert high,error,alert low' && m.status() === 'critical'
    value = 50; await m.check()
    return first && held && seen.slice(3).join() === 'recovery high,recovery low' && m.status() === 'healthy'
  })

  await test('start takes the first reading at once', async () => {
    let n = 0
    const m = monitor(() => { n++; return 1 }, { intervalMs: 10_000 })
    m.start(); await delay(10); m.stop()
    return n === 1
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  // Added 29 Nov 2026 (TypeScript mutation sweep): an alert exactly one cooldown after the last
  // one is sent (the cooldown is "at least cooldownMs apart").
  await test('alert exactly one cooldown later is sent', async () => {
    let t = 0
    let v = 100
    const alerts: unknown[] = []
    const mon = monitor(() => v, {
      thresholds: { high: { check: (x) => (x as number) > 50, severity: 'warning' } },
      cooldownMs: 10, now: () => t,
    })
    mon.on('alert', (a) => alerts.push(a))
    await mon.check()           // t=0: alert
    t = 5; v = 10; await mon.check()   // recovery
    t = 10; v = 100; await mon.check() // 10 - 0 = cooldown: alert again
    return alerts.length === 2
  })

  // Added 29 Nov 2026 (SCENARIOS S10): after stop, no new readings. The first reading, taken at once
  // by start, used to land after an immediate stop.
  await test('S10: a reading that comes back after stop is not kept', async () => {
    const mon = monitor(() => 1, { intervalMs: 50 })
    mon.start()
    mon.stop()
    const count = mon.history().length
    await new Promise((r) => setTimeout(r, 120))
    return mon.history().length === count
  })

  await test('an interval longer than one timer can hold does not poll every millisecond', async () => {
    let probes = 0
    const mon = monitor(() => { probes++; return 1 }, { intervalMs: 30 * 86400000 })
    mon.start()
    await new Promise((r) => setTimeout(r, 40))
    mon.stop()
    return probes === 1
  })

  console.log(`monitor: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
