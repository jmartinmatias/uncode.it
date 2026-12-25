import { circuitBreaker, CircuitBreakerOpenError } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) { passed++; console.log(`✅ ${name}`) }
    else        { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function run() {
  // S1: Success in closed state
  await test('S1: success in closed state', () => {
    const cb = circuitBreaker((x: number) => x * 2)
    const result = cb.call(5)
    return result === 10 && cb.getState() === 'closed'
  })

  // S2: Failures increment but stay closed below threshold
  await test('S2: failures increment below threshold', () => {
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      { failureThreshold: 3 },
    )
    try { cb.call() } catch {}
    try { cb.call() } catch {}
    return cb.getState() === 'closed' && cb.getFailureCount() === 2
  })

  // S3: Threshold reached → open
  await test('S3: threshold reached opens circuit', () => {
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      { failureThreshold: 3 },
    )
    try { cb.call() } catch {}
    try { cb.call() } catch {}
    try { cb.call() } catch {}
    return cb.getState() === 'open'
  })

  // S4: Open state — calls fail immediately with CircuitBreakerOpenError
  await test('S4: open state throws CircuitBreakerOpenError', () => {
    let callCount = 0
    const cb = circuitBreaker(
      () => { callCount++; throw new Error('fail') },
      { failureThreshold: 1 },
    )
    try { cb.call() } catch {}
    // Now open — next call should not invoke fn
    callCount = 0
    try {
      cb.call()
      return false
    } catch (e) {
      return e instanceof CircuitBreakerOpenError && callCount === 0
    }
  })

  // S5: Open → half-open after timeout
  await test('S5: open → half-open after timeout', async () => {
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      { failureThreshold: 1, timeout: 50 },
    )
    try { cb.call() } catch {}
    if (cb.getState() !== 'open') return false
    await delay(80)
    return cb.getState() === 'half-open'
  })

  // S6: Half-open success → closed
  await test('S6: half-open success closes circuit', async () => {
    let attempt = 0
    const cb = circuitBreaker(
      (x: number) => { attempt++; if (attempt <= 1) throw new Error('fail'); return x },
      { failureThreshold: 1, timeout: 50 },
    )
    try { cb.call(1) } catch {}
    await delay(80)
    const result = cb.call(42)
    return result === 42 && cb.getState() === 'closed'
  })

  // S7: Half-open failure → open again
  await test('S7: half-open failure reopens circuit', async () => {
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      { failureThreshold: 1, timeout: 50 },
    )
    try { cb.call() } catch {}
    await delay(80)
    try { cb.call() } catch {}
    return cb.getState() === 'open'
  })

  // S8: Success resets failure counter
  await test('S8: success resets failure counter', () => {
    let attempt = 0
    const cb = circuitBreaker(
      () => { attempt++; if (attempt === 2) throw new Error('fail'); return attempt },
      { failureThreshold: 3 },
    )
    cb.call() // success → failureCount = 0
    try { cb.call() } catch {} // fail → failureCount = 1
    cb.call() // success → failureCount = 0
    return cb.getFailureCount() === 0 && cb.getState() === 'closed'
  })

  // S9: Manual reset
  await test('S9: manual reset', () => {
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      { failureThreshold: 1 },
    )
    try { cb.call() } catch {}
    if (cb.getState() !== 'open') return false
    cb.reset()
    return cb.getState() === 'closed' && cb.getFailureCount() === 0
  })

  // S10: onStateChange callback
  await test('S10: onStateChange callback', () => {
    const changes: string[] = []
    const cb = circuitBreaker(
      () => { throw new Error('fail') },
      {
        failureThreshold: 1,
        onStateChange: (from, to) => changes.push(`${from}->${to}`),
      },
    )
    try { cb.call() } catch {}
    return changes.length === 1 && changes[0] === 'closed->open'
  })

  // S11: forceOpen
  await test('S11: forceOpen', () => {
    const cb = circuitBreaker((x: number) => x)
    cb.forceOpen()
    return cb.getState() === 'open'
  })

  // S12: forceOpen then call throws
  await test('S12: forceOpen then call throws CircuitBreakerOpenError', () => {
    const cb = circuitBreaker((x: number) => x)
    cb.forceOpen()
    try {
      cb.call(1)
      return false
    } catch (e) {
      return e instanceof CircuitBreakerOpenError
    }
  })

  // S13: async function support
  await test('S13: async function — success', async () => {
    const cb = circuitBreaker(async (x: number) => x * 2)
    const result = await cb.call(5)
    return result === 10 && cb.getState() === 'closed'
  })

  // S14: async function — failure counts
  await test('S14: async function — failure opens circuit', async () => {
    const cb = circuitBreaker(
      async () => { throw new Error('async fail') },
      { failureThreshold: 2 },
    )
    try { await cb.call() } catch {}
    try { await cb.call() } catch {}
    return cb.getState() === 'open'
  })

  // S15: successThreshold in half-open
  await test('S15: successThreshold > 1 in half-open', async () => {
    let attempt = 0
    const cb = circuitBreaker(
      () => { attempt++; if (attempt <= 1) throw new Error('fail'); return attempt },
      { failureThreshold: 1, successThreshold: 2, timeout: 50 },
    )
    try { cb.call() } catch {} // fail → open
    await delay(80)
    cb.call() // half-open, 1 success — still half-open
    const stateAfterOne = cb.getState()
    cb.call() // 2 successes — now closed
    return stateAfterOne === 'half-open' && cb.getState() === 'closed'
  })

  // S16: Default failureThreshold is 5
  await test('S16: default failureThreshold is 5', () => {
    const cb = circuitBreaker(() => { throw new Error('fail') })
    for (let i = 0; i < 4; i++) { try { cb.call() } catch {} }
    if (cb.getState() !== 'closed') return false
    try { cb.call() } catch {}
    return cb.getState() === 'open'
  })

  // S17: CircuitBreakerOpenError properties
  await test('S17: CircuitBreakerOpenError has correct name', () => {
    const e = new CircuitBreakerOpenError()
    return e.name === 'CircuitBreakerOpenError' && e.message === 'Circuit breaker is open' && e instanceof Error
  })

  // Rules proved in Lean (breaker section of proofs/lean/Uncode/Level2.lean), about a model;
  // this code is tested against them
  const boom = () => { throw new Error('x') }
  const tryCall = (h: { call: (...a: any[]) => any }, ...a: any[]) => { try { return h.call(...a) } catch (e) { return e } }

  await test('rule: enough failures in a row always open it, whenever they happen; fewer do not', () => {
    for (const limit of [1, 2, 5]) {
      let t = 0
      const cb = circuitBreaker(boom, { failureThreshold: limit, now: () => t })
      for (let i = 0; i < limit - 1; i++) { t += 1000; tryCall(cb) }
      if (cb.getState() !== 'closed') return false
      t += 1000; tryCall(cb)
      if (cb.getState() !== 'open') return false
    }
    return true
  })

  await test('rule: a success wipes the count, so only failures in a row count', () => {
    let fail = true
    const cb = circuitBreaker(() => { if (fail) throw new Error('x'); return 1 }, { failureThreshold: 2 })
    tryCall(cb); fail = false; tryCall(cb); fail = true; tryCall(cb)
    return cb.getState() === 'closed' && cb.getFailureCount() === 1
  })

  await test('rule: an open breaker refuses without calling, and nothing changes', () => {
    let calls = 0; let t = 0
    const cb = circuitBreaker(() => { calls++; throw new Error('x') }, { failureThreshold: 1, timeout: 100, now: () => t })
    tryCall(cb); t = 99
    const refused = [tryCall(cb), tryCall(cb)].every(e => e instanceof CircuitBreakerOpenError)
    return refused && calls === 1 && cb.getState() === 'open'
  })

  await test('rule: after the wait one trial goes through; a failed trial reopens and the wait starts again', () => {
    let calls = 0; let t = 0
    const cb = circuitBreaker(() => { calls++; throw new Error('x') }, { failureThreshold: 1, timeout: 100, now: () => t })
    tryCall(cb); t = 100; tryCall(cb)
    const reopened = cb.getState() === 'open' && calls === 2
    t = 199
    const stillShut = tryCall(cb) instanceof CircuitBreakerOpenError && calls === 2
    t = 200; tryCall(cb)
    return reopened && stillShut && calls === 3
  })

  await test('rule: enough good trials close it; too few leave it half-open', () => {
    let fail = true; let t = 0
    const cb = circuitBreaker(() => { if (fail) throw new Error('x'); return 1 }, { failureThreshold: 1, successThreshold: 3, timeout: 100, now: () => t })
    tryCall(cb); t = 100; fail = false
    tryCall(cb); tryCall(cb)
    const half = cb.getState() === 'half-open'
    tryCall(cb)
    return half && cb.getState() === 'closed' && cb.getFailureCount() === 0
  })

  await test('rule: reset closes it from any state with nothing counted', () => {
    const cb = circuitBreaker(boom, { failureThreshold: 3 })
    tryCall(cb); tryCall(cb); cb.reset(); tryCall(cb)
    const afterClosedReset = cb.getState() === 'closed' && cb.getFailureCount() === 1
    tryCall(cb); tryCall(cb); cb.reset()
    return afterClosedReset && cb.getState() === 'closed' && cb.getFailureCount() === 0
  })

  // Until 25 Dec 2026 the counts were wiped after the listener was told: it saw a closed breaker with
  // as many failures as the limit, and one failed call it made then opened the breaker again.
  await test('rule: a listener told that it closed finds nothing counted, after good trials and after a reset', () => {
    for (const how of ['trial', 'reset']) {
      let fail = true; const seen: string[] = []; let calls = false
      const cb = circuitBreaker(() => { if (fail) throw new Error('x'); return 1 }, { failureThreshold: 3, timeout: 0, onStateChange: (_, to) => {
        seen.push(`${to} ${cb.getFailureCount()}`)
        if (to === 'closed' && calls) { fail = true; tryCall(cb) }
      } })
      for (let i = 0; i < 3; i++) tryCall(cb)
      calls = true; fail = false
      if (how === 'trial') tryCall(cb); else cb.reset()
      if (seen[seen.length - 1] !== 'closed 0' || cb.getState() !== 'closed' || cb.getFailureCount() !== 1) return false
    }
    return true
  })

  await test('rule: a trial the listener makes is the first of its half-open', () => {
    let fail = true; let probing = false
    const cb = circuitBreaker(() => { if (fail) throw new Error('x'); return 1 }, { failureThreshold: 1, successThreshold: 2, timeout: 0, onStateChange: (_, to) => { if (to === 'half-open' && probing) cb.call() } })
    tryCall(cb); fail = false; tryCall(cb) // one good trial of two
    fail = true; tryCall(cb); fail = false; probing = true // open again
    const half = cb.getState() === 'half-open' // one good trial, the listener's
    tryCall(cb)
    return half && cb.getState() === 'closed'
  })

  await test('outside the model: in half-open only one trial runs at a time', async () => {
    let t = 0; let inFlight = 0; let most = 0
    const cb = circuitBreaker(async () => { inFlight++; most = Math.max(most, inFlight); await new Promise(r => setTimeout(r, 5)); inFlight--; return 1 }, { failureThreshold: 1, timeout: 10, now: () => t })
    cb.forceOpen(); t = 20
    const results = await Promise.allSettled([0, 1, 2].map(async () => cb.call()))
    return most === 1 && results.filter(r => r.status === 'fulfilled').length === 1
      && results.filter(r => r.status === 'rejected' && (r as PromiseRejectedResult).reason instanceof CircuitBreakerOpenError).length === 2
      && cb.getState() === 'closed'
  })

  await test('outside the model: a call that started before the breaker changed state is not counted afterwards', async () => {
    let t = 0; let release: (v: number) => void = () => {}; let mode = 'slow'
    const cb = circuitBreaker((): any => (mode === 'slow' ? new Promise<number>(r => { release = r }) : boom()), { failureThreshold: 1, timeout: 10, now: () => t })
    const slow = cb.call(); mode = 'fail'
    tryCall(cb); t = 20
    const before = cb.getState()
    release(1)
    return (await slow) === 1 && before === 'half-open' && cb.getState() === 'half-open'
  })

  await test('outside the model: a limit or a wait that is not a number does not disable the breaker', () => {
    const a = circuitBreaker(boom, { failureThreshold: NaN })
    tryCall(a)
    let t = 0
    const b = circuitBreaker(boom, { failureThreshold: 0, timeout: NaN, now: () => t })
    tryCall(b)
    return a.getState() === 'open' && b.getState() === 'half-open'
  })

  await test('outside the model: a state-change callback that fails changes neither the breaker nor the answer', async () => {
    let t = 0; let up = false; let late = 0
    const onLate = (): void => { late++ }
    process.on('unhandledRejection', onLate)
    const counts: number[] = []
    for (const listener of [() => { throw new Error('listener') }, async () => { throw new Error('listener') }]) {
      const cb = circuitBreaker(() => { if (!up) throw new Error('down'); return 'up' }, {
        failureThreshold: 3, successThreshold: 2, timeout: 10, now: () => t, onStateChange: listener,
      })
      const answer = (): string => { try { return cb.call() } catch (e) { return (e as Error).message } }
      up = false
      if (answer() + answer() + answer() !== 'downdowndown' || cb.getState() !== 'open') return false
      t += 20; up = true
      if (answer() !== 'up' || cb.getState() !== 'half-open') return false
      if (answer() !== 'up' || cb.getState() !== 'closed') return false
      counts.push(cb.getFailureCount())
      up = false
      if (answer() !== 'down' || cb.getState() !== 'closed') return false // one failure of three
      cb.forceOpen(); cb.reset()
      counts.push(cb.getFailureCount())
    }
    await new Promise((r) => setTimeout(r, 5))
    process.off('unhandledRejection', onLate)
    return late === 0 && counts.every((n) => n === 0)
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`circuit-breaker: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
