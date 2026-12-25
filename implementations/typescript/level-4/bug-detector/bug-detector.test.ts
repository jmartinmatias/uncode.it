/**
 * Test suite for bug-detector -- Level 4
 */

import {
  bugDetector,
  type BugDetector,
  type DetectionRule,
  type ProbeResult,
  type Alert,
  type HealthState,
} from './bug-detector'

// ---- Custom test runner --------------------------------------------------

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`  PASS: ${name}`) }
    else    { failed++; console.log(`  FAIL: ${name}`) }
  } catch (e) {
    failed++; console.log(`  FAIL: ${name} -- threw: ${e}`)
  }
}

function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

// ---- Tests ---------------------------------------------------------------

async function run() {
  console.log('bug-detector -- Level 4 tests\n')

  // -- Basic creation & state --

  await test('creates with healthy initial state', () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 42 },
      [],
      a => alerts.push(a),
    )
    return bd.state() === 'healthy'
  })

  await test('manual check returns probe result', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 'hello' },
      [],
      () => {},
    )
    const result = await bd.check()
    return result.value === 'hello' && result.responseMs >= 0 && result.timestamp > 0
  })

  await test('history is populated after checks', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [],
      () => {},
    )
    await bd.check()
    await bd.check()
    await bd.check()
    return bd.history().length === 3 && bd.history(2).length === 2
  })

  await test('maxHistory limits history size', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [],
      () => {},
      { maxHistory: 3 },
    )
    for (let i = 0; i < 5; i++) await bd.check()
    return bd.history().length === 3
  })

  // -- Probe types --

  await test('function target probe works', async () => {
    let counter = 0
    const bd = bugDetector(
      { type: 'function', fn: () => ++counter },
      [],
      () => {},
    )
    const r1 = await bd.check()
    const r2 = await bd.check()
    return r1.value === 1 && r2.value === 2
  })

  await test('custom target probe works', async () => {
    const bd = bugDetector(
      {
        type: 'custom',
        probe: () => ({
          value: 'custom-data',
          responseMs: 10,
          timestamp: Date.now(),
          metadata: { source: 'test' },
        }),
      },
      [],
      () => {},
    )
    const result = await bd.check()
    return result.value === 'custom-data' && result.metadata?.source === 'test'
  })

  await test('stream target probe works', async () => {
    let readCount = 0
    const bd = bugDetector(
      { type: 'stream', source: { read: () => ++readCount } },
      [],
      () => {},
    )
    const r = await bd.check()
    return r.value === 1
  })

  await test('probe error is captured, not thrown', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => { throw new Error('boom') } },
      [],
      () => {},
    )
    const result = await bd.check()
    return result.error !== undefined && result.error.message === 'boom'
  })

  // -- Detection rules --

  await test('rule fires alert on anomaly', async () => {
    const alerts: Alert[] = []
    const rule: DetectionRule = {
      name: 'always-bad',
      check: () => true,
      severity: 'warn',
    }
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [rule],
      a => alerts.push(a),
    )
    await bd.check()
    return alerts.length === 1 && alerts[0].rule === 'always-bad' && alerts[0].severity === 'warn'
  })

  await test('rule does not fire when check returns false', async () => {
    const alerts: Alert[] = []
    const rule: DetectionRule = {
      name: 'never-bad',
      check: () => false,
      severity: 'critical',
    }
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [rule],
      a => alerts.push(a),
    )
    await bd.check()
    return alerts.length === 0
  })

  await test('multiple rules can fire on same reading', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 100 },
      [
        { name: 'rule-a', check: () => true, severity: 'info' },
        { name: 'rule-b', check: () => true, severity: 'warn' },
      ],
      a => alerts.push(a),
    )
    await bd.check()
    return alerts.length === 2
  })

  // -- Consecutive rule --

  await test('consecutive rule requires N failures before firing', async () => {
    const alerts: Alert[] = []
    const rule: DetectionRule = {
      name: 'triple',
      check: () => true,
      severity: 'warn',
      consecutive: 3,
    }
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [rule],
      a => alerts.push(a),
      { cooldownMs: 0 },
    )
    await bd.check() // 1
    await bd.check() // 2
    const alertsBefore = alerts.length
    await bd.check() // 3 -- should fire
    return alertsBefore === 0 && alerts.length === 1
  })

  // -- Window rule --

  await test('window rule fires when threshold reached within window', async () => {
    const alerts: Alert[] = []
    let callCount = 0
    const rule: DetectionRule = {
      name: 'window-check',
      check: (r) => {
        // Anomaly on calls 1, 3, 5 (odd)
        return (r.value as number) % 2 === 1
      },
      severity: 'warn',
      window: { size: 5, threshold: 3 },
    }
    const bd = bugDetector(
      { type: 'function', fn: () => ++callCount },
      [rule],
      a => alerts.push(a),
      { cooldownMs: 0 },
    )
    await bd.check() // 1 (anomaly)
    await bd.check() // 2 (ok)
    await bd.check() // 3 (anomaly)
    const alertsBefore = alerts.length
    await bd.check() // 4 (ok)
    await bd.check() // 5 (anomaly) -- 3/5 threshold met
    return alertsBefore === 0 && alerts.length >= 1
  })

  // -- Cooldown --

  await test('cooldown suppresses duplicate alerts', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'always', check: () => true, severity: 'warn' }],
      a => alerts.push(a),
      { cooldownMs: 60000 },
    )
    await bd.check()
    await bd.check()
    await bd.check()
    return alerts.length === 1
  })

  await test('cooldown of 0 allows repeated alerts', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'always', check: () => true, severity: 'warn' }],
      a => alerts.push(a),
      { cooldownMs: 0 },
    )
    await bd.check()
    await bd.check()
    await bd.check()
    return alerts.length === 3
  })

  // -- State machine transitions --

  await test('warn alert transitions state to degraded', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'warn-rule', check: () => true, severity: 'warn' }],
      () => {},
    )
    await bd.check()
    return bd.state() === 'degraded'
  })

  await test('critical alert transitions state to critical', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'crit-rule', check: () => true, severity: 'critical' }],
      () => {},
    )
    await bd.check()
    return bd.state() === 'critical'
  })

  await test('recovery after consecutive clean readings', async () => {
    let shouldFail = true
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{
        name: 'toggler',
        check: () => shouldFail,
        severity: 'warn',
      }],
      () => {},
      { cooldownMs: 0 },
    )
    await bd.check() // alert -> degraded
    shouldFail = false
    await bd.check() // recovery check 1
    await bd.check() // recovery check 2
    await bd.check() // recovery check 3 -> healthy
    return bd.state() === 'healthy'
  })

  // -- Events --

  await test('emits probe event on check', async () => {
    const probes: ProbeResult[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 99 },
      [],
      () => {},
    )
    bd.on('probe', p => probes.push(p))
    await bd.check()
    return probes.length === 1 && probes[0].value === 99
  })

  await test('emits anomaly event when rule detects issue', async () => {
    const anomalies: { rule: string }[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'test-rule', check: () => true, severity: 'info' }],
      () => {},
    )
    bd.on('anomaly', a => anomalies.push(a))
    await bd.check()
    return anomalies.length === 1 && anomalies[0].rule === 'test-rule'
  })

  await test('emits recovery event when rule recovers', async () => {
    let shouldFail = true
    const recoveries: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'rec-rule', check: () => shouldFail, severity: 'warn' }],
      () => {},
    )
    bd.on('recovery', r => recoveries.push(r))
    await bd.check() // alert
    shouldFail = false
    await bd.check() // recovery
    return recoveries.length === 1 && recoveries[0].rule === 'rec-rule'
  })

  await test('emits stateChange event', async () => {
    const changes: { from: HealthState; to: HealthState }[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'sc', check: () => true, severity: 'warn' }],
      () => {},
    )
    bd.on('stateChange', c => changes.push(c))
    await bd.check()
    return changes.length === 1 && changes[0].from === 'healthy' && changes[0].to === 'degraded'
  })

  await test('onStateChange callback is called', async () => {
    const changes: { from: HealthState; to: HealthState }[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'cb', check: () => true, severity: 'critical' }],
      () => {},
      { onStateChange: (from, to) => changes.push({ from, to }) },
    )
    await bd.check()
    return changes.length === 1 && changes[0].to === 'critical'
  })

  await test('onRecovery callback is called', async () => {
    let shouldFail = true
    const recoveryCalls: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'rec', check: () => shouldFail, severity: 'warn' }],
      () => {},
      { onRecovery: a => recoveryCalls.push(a) },
    )
    await bd.check()
    shouldFail = false
    await bd.check()
    return recoveryCalls.length === 1
  })

  // -- Dynamic rule management --

  await test('addRule adds a new rule dynamically', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [],
      a => alerts.push(a),
    )
    await bd.check()
    bd.addRule({ name: 'new-rule', check: () => true, severity: 'info' })
    await bd.check()
    return alerts.length === 1 && alerts[0].rule === 'new-rule'
  })

  await test('removeRule removes a rule dynamically', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{ name: 'removable', check: () => true, severity: 'info' }],
      a => alerts.push(a),
      { cooldownMs: 0 },
    )
    await bd.check()
    bd.removeRule('removable')
    await bd.check()
    return alerts.length === 1 // only the first one
  })

  // -- Start/Stop --

  await test('start and stop control the observation loop', async () => {
    let probeCount = 0
    const bd = bugDetector(
      { type: 'function', fn: () => ++probeCount },
      [],
      () => {},
      { intervalMs: 50 },
    )
    bd.start()
    await delay(160)
    bd.stop()
    const count1 = probeCount
    await delay(100)
    const count2 = probeCount
    return count1 >= 2 && count2 === count1
  })

  await test('start is idempotent', () => {
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [],
      () => {},
      { intervalMs: 1000 },
    )
    bd.start()
    bd.start() // should not create second timer
    bd.stop()
    return true
  })

  // -- Alert object shape --

  await test('alert contains expected fields', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 'val' },
      [{ name: 'shape-test', check: () => true, severity: 'warn' }],
      a => alerts.push(a),
    )
    await bd.check()
    const a = alerts[0]
    return (
      a.rule === 'shape-test' &&
      a.severity === 'warn' &&
      a.reading !== undefined &&
      a.reading.value === 'val' &&
      Array.isArray(a.history) &&
      typeof a.timestamp === 'number' &&
      typeof a.process === 'string' &&
      typeof a.state === 'string' &&
      typeof a.message === 'string'
    )
  })

  // -- Edge cases --

  await test('probe returning error still records in history', async () => {
    const bd = bugDetector(
      { type: 'function', fn: () => { throw new Error('fail') } },
      [],
      () => {},
    )
    await bd.check()
    const h = bd.history()
    return h.length === 1 && h[0].error !== undefined
  })

  await test('rule check exception is caught gracefully', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [{
        name: 'throws',
        check: () => { throw new Error('rule error') },
        severity: 'warn',
      }],
      a => alerts.push(a),
    )
    await bd.check() // should not throw
    return alerts.length === 0 // exception -> treated as non-anomaly
  })

  await test('empty rules list means no alerts', async () => {
    const alerts: Alert[] = []
    const bd = bugDetector(
      { type: 'function', fn: () => 1 },
      [],
      a => alerts.push(a),
    )
    await bd.check()
    await bd.check()
    return alerts.length === 0
  })

  await test('http target probe works with custom probe function', async () => {
    const bd = bugDetector(
      {
        type: 'http',
        url: 'http://localhost:9999',
        probe: () => ({
          value: { url: 'http://localhost:9999', status: 200 },
          responseMs: 1,
          timestamp: Date.now(),
        }),
      },
      [],
      () => {},
    )
    const r = await bd.check()
    return r.value !== undefined && r.responseMs >= 0
  })

  await test('http target probe throws without probe function', async () => {
    const bd = bugDetector(
      { type: 'http', url: 'http://localhost:9999' },
      [],
      () => {},
    )
    const r = await bd.check()
    return r.error !== undefined && r.error.message.includes('not implemented')
  })

  await test('process target probe works with custom probe function', async () => {
    const bd = bugDetector(
      {
        type: 'process',
        pid: 12345,
        probe: () => ({
          value: { pid: 12345, alive: true },
          responseMs: 0,
          timestamp: Date.now(),
        }),
      },
      [],
      () => {},
    )
    const r = await bd.check()
    return (r.value as { pid: number }).pid === 12345
  })

  await test('process target probe throws without probe function', async () => {
    const bd = bugDetector(
      { type: 'process', pid: 12345 },
      [],
      () => {},
    )
    const r = await bd.check()
    return r.error !== undefined && r.error.message.includes('not implemented')
  })

  // -- Found while writing the bug detector's rules (29 Nov 2026) --

  function clocked(rules: any[], opts: any = {}) {
    let clock = 0, cur = ''
    const alerts: any[] = []
    const d = bugDetector({ type: 'function', fn: () => { if (cur === 'e') throw new Error('down'); return cur } }, rules,
      (a) => alerts.push(a), { now: () => clock, ...opts } as any)
    return { d, alerts, at: async (t: number, v: string) => { clock = t; cur = v; return d.check() } }
  }

  await test('a function target opens the circuit after the failures', async () => {
    const { d, at } = clocked([], { circuitBreaker: { threshold: 2, resetMs: 100 } })
    await at(0, 'e'); await at(1, 'e')
    return d.state() === 'dead'
  })

  await test('a rule that recovered does not alert again inside its cooldown', async () => {
    const { alerts, at } = clocked([{ name: 'r', severity: 'warn', check: (r: any) => r.value === 'bad' }], { cooldownMs: 100 })
    await at(0, 'bad'); await at(1, 'ok'); await at(2, 'bad')
    return alerts.length === 1
  })

  await test('critical goes to degraded when only a warning is left', async () => {
    const { d, at } = clocked([
      { name: 'c', severity: 'critical', check: (r: any) => r.value.includes('c') },
      { name: 'w', severity: 'warn', check: (r: any) => r.value.includes('w') },
    ])
    await at(0, 'cw'); const first = d.state()
    await at(1, 'w')
    return first === 'critical' && d.state() === 'degraded'
  })

  await test('a windowed rule stays active while its window holds enough', async () => {
    const { d, at } = clocked([{ name: 'r', severity: 'warn', check: (r: any) => r.value === 'bad', window: { size: 4, threshold: 2 } }])
    let recovered = 0
    d.on('recovery', () => { recovered++ })
    await at(0, 'bad'); await at(1, 'bad'); await at(2, 'ok')
    return d.state() === 'degraded' && recovered === 0
  })

  // -- 6 Dec 2026 --

  // The default had been brought down from 3 to 1 on 30 Nov; the spec says "for N consecutive readings".
  await test('three clean readings bring the health back by default', async () => {
    const { d, at } = clocked([{ name: 'r', severity: 'critical', check: (r: any) => r.value === 'bad' }], { cooldownMs: 0 })
    const states: string[] = []
    for (const [t, v] of ['bad', 'ok', 'ok', 'bad', 'ok', 'ok', 'ok', 'ok'].entries()) { await at(t, v); states.push(d.state()) }
    const one = clocked([{ name: 'r', severity: 'warn', check: (r: any) => r.value === 'bad' }], { recoveryReadings: 1 })
    await one.at(0, 'bad'); await one.at(1, 'ok')
    return states.join() === [...Array(6).fill('critical'), 'healthy', 'healthy'].join() && one.d.state() === 'healthy'
  })

  // A rule whose check threw counted as "no anomaly": an active rule recovered and the health
  // improved because the check itself had broken, and nothing was said.
  await test('a check that starts throwing leaves its rule as it was', async () => {
    const hot = (r: any): boolean => { if (r.value === 'broken') throw new TypeError('cannot read the value'); return r.value === 'bad' }
    const { d, alerts, at } = clocked([
      { name: 'hot', severity: 'critical', check: hot },
      { name: 'other', severity: 'info', check: (r: any) => r.value === 'broken' },
    ], { cooldownMs: 0, recoveryReadings: 2 })
    const seen: string[] = []
    d.on('recovery', (e: any) => { seen.push('recovery ' + e.rule) })
    d.on('error', () => { seen.push('error') })
    await at(0, 'bad')
    const first = d.state() === 'critical' && alerts.map((a) => a.rule).join() === 'hot'
    await at(1, 'broken')
    const held = seen.join() === 'error' && d.state() === 'critical' && alerts.map((a) => a.rule).join() === 'hot,other'
    await at(2, 'ok')
    const recovered = seen.join() === 'error,recovery hot,recovery other' && d.state() === 'critical'
    await at(3, 'broken'); const waiting = d.state() === 'critical'
    await at(4, 'ok'); const healthy = d.state() === 'healthy'
    await at(5, 'broken')
    return first && held && recovered && waiting && healthy && d.state() === 'healthy' && seen.filter((x) => x === 'error').length === 3
  })

  // ---- one trial on an open circuit, whoever asks (7 Dec 2026) ----
  // bd_no_second_trial, bd_trial_decides, bd_late_result_changes_nothing
  const slow = (threshold = 1, reset = 10) => {
    const out: { ok: (v: unknown) => void; fail: (e: Error) => void }[] = []
    const seen = { alerts: [] as string[], opened: 0, changes: [] as string[] }
    let clock = 0
    const d = bugDetector(
      { type: 'function', fn: () => new Promise((ok, fail) => { out.push({ ok, fail }) }) },
      [{ name: 'bad', severity: 'warn', check: (r: any) => r.value === 'bad' }],
      (a) => { seen.alerts.push(a.rule) },
      { cooldownMs: 0, circuitBreaker: { threshold, resetMs: reset }, recoveryReadings: 1, now: () => clock,
        onStateChange: (a: string, b: string) => { seen.changes.push(a + '>' + b) } } as any)
    d.on('circuitOpen', () => { seen.opened++ })
    const turn = async () => { for (let i = 0; i < 5; i++) await Promise.resolve() }
    // a check whose probe stays out: `done` is set once the check has answered
    const ask = async () => {
      const c: { done?: any; p: Promise<any> } = { p: Promise.resolve() }
      c.p = d.check().then((r) => { c.done = r; return r })
      await turn()
      return c
    }
    return { d, out, seen, ask, at: (t: number) => { clock = t } }
  }

  // The loop's trial and a check made by hand both passed the open circuit once the reset was
  // over, so a dead target got two probes, and each outcome moved the circuit.
  await test('a second check while the trial is out probes nothing', async () => {
    const { d, out, seen, ask, at } = slow()
    const first = await ask(); out.pop()!.fail(new Error('down')); await first.p
    if (d.state() !== 'dead') return false
    at(10)
    const trial = await ask()
    let ok = out.length === 1
    for (const t of [10, 11, 500]) {
      at(t)
      const second = await ask()
      ok = ok && second.done?.error?.message === 'circuit open' && out.length === 1 && d.state() === 'dead'
    }
    at(12)
    out.pop()!.fail(new Error('still down'))
    ok = ok && (await trial.p).error.message === 'still down' && d.state() === 'dead' && seen.opened === 1
    at(19)
    ok = ok && (await d.check()).error?.message === 'circuit open' && out.length === 0
    at(20)
    const next = await ask()
    const beside = await ask()
    ok = ok && out.length === 1 && beside.done?.error?.message === 'circuit open'
    out.pop()!.ok('bad')
    const r = await next.p
    return ok && r.value === 'bad' && d.state() === 'degraded' && seen.alerts.join() === 'bad' && d.history().length === 3
  })

  // Such a result was handled as if the circuit were closed: a failure opened it a second time
  // and moved the wait, a clean reading made the health healthy with the circuit still open.
  await test('a result that lands after the circuit opened changes nothing', async () => {
    let ok = true
    for (const late of ['ok', 'bad', new Error('down')]) {
      const { d, out, seen, ask, at } = slow()
      const first = await ask()
      const second = await ask()
      ok = ok && out.length === 2
      out.shift()!.fail(new Error('down')); await first.p
      ok = ok && d.state() === 'dead' && seen.opened === 1
      at(5)
      if (late instanceof Error) out.pop()!.fail(late); else out.pop()!.ok(late)
      const r = await second.p
      ok = ok && (late instanceof Error ? r.error === late : r.value === late)
      ok = ok && d.state() === 'dead' && seen.opened === 1 && seen.alerts.length === 0 && seen.changes.join() === 'healthy>dead'
      ok = ok && d.history().length === 2
      at(9)
      ok = ok && (await d.check()).error?.message === 'circuit open'
      at(10)
      const trial = await ask()
      ok = ok && out.length === 1
      out.pop()!.ok('ok'); await trial.p
      ok = ok && d.state() === 'healthy'
    }
    return ok
  })

  await test('checks that overlap on a closed circuit all count', async () => {
    const { d, out, seen, ask } = slow(3)
    const a = await ask()
    const b = await ask()
    if (out.length !== 2) return false
    out.pop()!.ok('bad'); await b.p
    const degraded = d.state() === 'degraded' && seen.alerts.join() === 'bad'
    out.pop()!.ok('ok'); await a.p
    return degraded && d.state() === 'healthy'
  })

  await test('an interval longer than one timer can hold: a slow probe is not cut off, and there is no polling every millisecond', async () => {
    let probes = 0
    const bd = bugDetector(
      { type: 'function', fn: async () => { probes++; await new Promise((r) => setTimeout(r, 15)); return 'ok' } },
      [], () => {}, { intervalMs: 30 * 86400000 },
    )
    const reading = await bd.check()
    bd.start()
    await new Promise((r) => setTimeout(r, 30))
    bd.stop()
    return reading.value === 'ok' && !reading.error && probes === 1
  })

  // -- Summary --
  console.log(`\n${passed} passed, ${failed} failed, ${passed + failed} total`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => { console.error(e); process.exit(1) })
