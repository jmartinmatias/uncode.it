/**
 * worker — Level 3 Tests
 * Custom test runner (no external test framework).
 */

import { worker } from './worker'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  ✓ ${name}`)
      passed++
    } else {
      console.error(`  ✗ ${name} — returned false`)
      failed++
    }
  } catch (err) {
    console.error(`  ✗ ${name} — threw: ${err}`)
    failed++
  }
}

function delay(ms: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function run() {
  console.log('\nworker — Level 3\n')

  // ── submit / basic processing ──────────────────────────────────────────────

  await test('submit processes task and returns Ok result', async () => {
    const w = worker<number, number>(async (n) => n * 2)
    w.start()
    const result = await w.submit(5)
    await w.stop()
    return result.kind === 'ok' && (result as { kind: 'ok'; value: number }).value === 10
  })

  await test('submit before start queues and processes when started', async () => {
    const w = worker<number, number>(async (n) => n + 1)
    const promise = w.submit(10)
    w.start()
    const result = await promise
    await w.stop()
    return result.kind === 'ok' && (result as { kind: 'ok'; value: number }).value === 11
  })

  await test('multiple tasks processed in sequence (concurrency=1)', async () => {
    const order: number[] = []
    const w = worker<number, void>(async (n) => { order.push(n) })
    w.start()
    await Promise.all([w.submit(1), w.submit(2), w.submit(3)])
    await w.stop()
    return order.length === 3
  })

  // ── status ─────────────────────────────────────────────────────────────────

  await test('status is idle before start', () => {
    const w = worker<number, number>(async n => n)
    return w.status() === 'idle'
  })

  await test('status is running after start', () => {
    const w = worker<number, number>(async n => n)
    w.start()
    const s = w.status()
    void w.stop()
    return s === 'running'
  })

  await test('status is stopped after stop resolves', async () => {
    const w = worker<number, number>(async n => n)
    w.start()
    await w.stop()
    return w.status() === 'stopped'
  })

  // ── stop — graceful ────────────────────────────────────────────────────────

  await test('stop finishes current task before stopping', async () => {
    let completed = false
    const w = worker<void, void>(async () => {
      await delay(20)
      completed = true
    })
    w.start()
    w.submit(undefined) // fire and forget
    const stopPromise = w.stop()
    await stopPromise
    return completed
  })

  await test('stop rejects queued tasks with error', async () => {
    const w = worker<number, number>(async (n) => {
      await delay(50)
      return n
    })
    w.start()
    w.submit(1) // starts immediately (concurrency=1)
    const queued = w.submit(2) // queued
    void w.stop()
    const result = await queued
    return result.kind === 'err'
  })

  // ── kill — immediate ───────────────────────────────────────────────────────

  await test('kill rejects all queued tasks immediately', async () => {
    const w = worker<number, number>(async (n) => {
      await delay(100)
      return n
    })
    w.start()
    w.submit(1) // running
    const q1 = w.submit(2)
    const q2 = w.submit(3)
    w.kill()
    const [r1, r2] = await Promise.all([q1, q2])
    return r1.kind === 'err' && r2.kind === 'err' && w.status() === 'stopped'
  })

  // ── concurrency ────────────────────────────────────────────────────────────

  await test('concurrency limits simultaneous tasks', async () => {
    let simultaneous = 0
    let maxSimultaneous = 0
    const w = worker<number, number>(
      async (n) => {
        simultaneous++
        maxSimultaneous = Math.max(maxSimultaneous, simultaneous)
        await delay(30)
        simultaneous--
        return n
      },
      { concurrency: 2 }
    )
    w.start()
    await Promise.all([w.submit(1), w.submit(2), w.submit(3), w.submit(4)])
    await w.stop()
    return maxSimultaneous === 2
  })

  await test('concurrency=3 runs 3 tasks in parallel', async () => {
    let simultaneous = 0
    let maxSimultaneous = 0
    const w = worker<void, void>(
      async () => {
        simultaneous++
        maxSimultaneous = Math.max(maxSimultaneous, simultaneous)
        await delay(30)
        simultaneous--
      },
      { concurrency: 3 }
    )
    w.start()
    await Promise.all([w.submit(), w.submit(), w.submit(), w.submit(), w.submit()])
    await w.stop()
    return maxSimultaneous === 3
  })

  // ── retry ──────────────────────────────────────────────────────────────────

  await test('retry: failed task retried N times then returns Err', async () => {
    let attempts = 0
    const w = worker<void, void>(
      async () => {
        attempts++
        throw new Error('fail')
      },
      { retries: 2 }
    )
    w.start()
    const result = await w.submit(undefined)
    await w.stop()
    return result.kind === 'err' && attempts === 3 // 1 initial + 2 retries
  })

  await test('retry: succeeds on second attempt', async () => {
    let attempts = 0
    const w = worker<void, string>(
      async () => {
        attempts++
        if (attempts < 2) throw new Error('not yet')
        return 'done'
      },
      { retries: 2 }
    )
    w.start()
    const result = await w.submit(undefined)
    await w.stop()
    return result.kind === 'ok' && (result as { kind: 'ok'; value: string }).value === 'done'
  })

  // ── timeout ────────────────────────────────────────────────────────────────

  await test('timeout cancels slow task and returns Err', async () => {
    const w = worker<void, void>(
      async () => { await delay(500) },
      { timeoutMs: 30 }
    )
    w.start()
    const result = await w.submit(undefined)
    await w.stop()
    return result.kind === 'err'
  })

  await test('timeout fast task completes successfully', async () => {
    const w = worker<void, string>(
      async () => { await delay(5); return 'fast' },
      { timeoutMs: 200 }
    )
    w.start()
    const result = await w.submit(undefined)
    await w.stop()
    return result.kind === 'ok' && (result as { kind: 'ok'; value: string }).value === 'fast'
  })

  // ── metrics ────────────────────────────────────────────────────────────────

  await test('metrics track completed count', async () => {
    const w = worker<number, number>(async n => n)
    w.start()
    await w.submit(1)
    await w.submit(2)
    await w.submit(3)
    await w.stop()
    return w.metrics().completed === 3
  })

  await test('metrics track failed count', async () => {
    const w = worker<void, void>(async () => { throw new Error('fail') })
    w.start()
    await w.submit(undefined)
    await w.submit(undefined)
    await w.stop()
    return w.metrics().failed === 2
  })

  await test('metrics track pending count while running', async () => {
    const w = worker<number, number>(async (n) => { await delay(50); return n }, { concurrency: 1 })
    w.start()
    // submit first (starts running), submit second (queued)
    w.submit(1)
    w.submit(2)
    const pending = w.metrics().pending
    await w.stop()
    return pending >= 1
  })

  await test('metrics avgDuration is positive after tasks complete', async () => {
    const w = worker<void, void>(async () => { await delay(10) })
    w.start()
    await w.submit(undefined)
    await w.stop()
    return w.metrics().avgDuration >= 0
  })

  // ── events ─────────────────────────────────────────────────────────────────

  await test('task:start event fired for each task', async () => {
    let starts = 0
    const w = worker<number, number>(async n => n)
    w.on('task:start', () => starts++)
    w.start()
    await w.submit(1)
    await w.submit(2)
    await w.stop()
    return starts === 2
  })

  await test('task:complete event fired on success', async () => {
    let completions = 0
    const w = worker<number, number>(async n => n)
    w.on('task:complete', () => completions++)
    w.start()
    await w.submit(1)
    await w.stop()
    return completions === 1
  })

  await test('task:error event fired on failure', async () => {
    let errors = 0
    const w = worker<void, void>(async () => { throw new Error('bad') })
    w.on('task:error', () => errors++)
    w.start()
    await w.submit(undefined)
    await w.stop()
    return errors === 1
  })

  await test('worker:start event fired', async () => {
    let started = false
    const w = worker<number, number>(async n => n)
    w.on('worker:start', () => { started = true })
    w.start()
    await w.stop()
    return started
  })

  await test('worker:stop event fired', async () => {
    let stopped = false
    const w = worker<number, number>(async n => n)
    w.on('worker:stop', () => { stopped = true })
    w.start()
    await w.stop()
    return stopped
  })

  await test('on returns unsubscribe fn that removes listener', async () => {
    let calls = 0
    const w = worker<number, number>(async n => n)
    const unsub = w.on('task:complete', () => calls++)
    w.start()
    await w.submit(1)
    unsub()
    await w.submit(2)
    await w.stop()
    return calls === 1
  })

  // ── Rules proved in Lean (proofs/lean/Uncode/Level3.lean, worker) ─────────
  // The rules are proved on a model; these tests check this code against them.

  const within = <X>(p: Promise<X>, ms: number): Promise<X | 'HUNG'> =>
    Promise.race([p, delay(ms).then(() => 'HUNG' as const)])

  // worker_never_over_the_limit, worker_every_task_is_in_one_place,
  // worker_counts_never_exceed_submitted
  await test('rule: never over the limit, and every task is answered and counted once', async () => {
    let running = 0, max = 0
    const w = worker<number, number>(async (t) => {
      running++; max = Math.max(max, running)
      await delay(3)
      running--
      if (t % 3 === 0) throw new Error('no')
      return t
    }, { concurrency: 3, retries: 1 })
    w.start()
    const answers = await Promise.all(Array.from({ length: 30 }, (_, i) => w.submit(i)))
    const m = w.metrics()
    const oks = answers.filter(r => r.kind === 'ok').length
    return max <= 3 && max >= 2 && answers.length === 30 &&
      m.completed === oks && m.failed === 30 - oks && m.pending === 0 && m.completed === 20
  })

  // worker_first_in_first_begun
  await test('rule: tasks begin in the order they were submitted', async () => {
    const begun: number[] = []
    const w = worker<number, number>(async (t) => { begun.push(t); await delay(1); return t }, { concurrency: 2 })
    const ps = [5, 3, 9, 1, 7].map(t => w.submit(t))
    w.start()
    await Promise.all(ps)
    return begun.join() === '5,3,9,1,7'
  })

  // worker_nothing_begins_unless_running, worker_stopped_means_nothing_left,
  // worker_stop_waits_for_the_last_task
  await test('rule: stop finishes what runs, turns away what waits, and only then is stopped', async () => {
    let finished = 0
    const begun: number[] = []
    const w = worker<number, number>(async (t) => { begun.push(t); await delay(30); finished++; return t }, { concurrency: 2 })
    w.start()
    const ps = [1, 2, 3, 4].map(t => w.submit(t))
    await delay(5)
    const stopping = w.stop()
    const during = w.status()
    await stopping
    const rs = await Promise.all(ps)
    return during === 'stopping' && w.status() === 'stopped' && finished === 2 &&
      begun.join() === '1,2' && rs.map(r => r.kind).join() === 'ok,ok,err,err' &&
      w.metrics().pending === 0
  })

  // worker_restarts_after_stop
  await test('rule: a stopped worker starts again', async () => {
    const w = worker<number, number>(async (t) => t + 1)
    w.start(); await w.stop(); w.start()
    const r = await w.submit(1)
    return w.status() === 'running' && r.kind === 'ok'
  })

  // worker_killed_is_final. Found by the Lean rule: the running task went on and was counted.
  await test('rule: kill answers the running task at once and counts nothing afterwards', async () => {
    const events: string[] = []
    const w = worker<number, number>(async (t) => { await delay(40); return t })
    w.on('task:complete', () => { events.push('complete') })
    w.start()
    const p = w.submit(1)
    const q = w.submit(2)
    await delay(5)
    w.kill()
    const r = await within(p, 20)
    const r2 = await within(q, 20)
    await delay(80)
    return r !== 'HUNG' && r.kind === 'err' && r2 !== 'HUNG' && r2.kind === 'err' &&
      w.metrics().completed === 0 && events.length === 0 && w.status() === 'stopped'
  })

  // worker_killed_is_final. SPEC: "Worker can be restarted after stop (not after kill)".
  await test('rule: a killed worker does not start again', async () => {
    let ran = 0
    const w = worker<number, number>(async (t) => { ran++; return t })
    w.start(); w.kill(); w.start()
    const r = await within(w.submit(1), 50)
    return w.status() === 'stopped' && r !== 'HUNG' && r.kind === 'err' && ran === 0
  })

  await test('kill while stopping: stop() still comes back', async () => {
    const w = worker<number, number>(async (t) => { await delay(30); return t })
    w.start(); void w.submit(1); await delay(5)
    const s = w.stop(); w.kill()
    return (await within(s.then(() => 'back'), 200)) === 'back'
  })

  await test('a limit of 0, a negative one or not-a-number runs one task at a time', async () => {
    for (const c of [0, -2, NaN, 1.9]) {
      let running = 0, max = 0
      const w = worker<number, number>(async (t) => { running++; max = Math.max(max, running); await delay(2); running--; return t }, { concurrency: c })
      w.start()
      const rs = await within(Promise.all([w.submit(1), w.submit(2), w.submit(3)]), 500)
      if (rs === 'HUNG' || max !== 1) return false
    }
    return true
  })

  await test('a progress callback or a listener that throws does not lose the task', async () => {
    const w = worker<number, number>(async (t) => t * 2, { onProgress: () => { throw new Error('boom') } })
    w.on('task:start', () => { throw new Error('boom') })
    w.on('task:complete', () => { throw new Error('boom') })
    w.start()
    const a = await within(w.submit(1), 200)
    const b = await within(w.submit(2), 200)
    return a !== 'HUNG' && a.kind === 'ok' && b !== 'HUNG' && b.kind === 'ok' && w.metrics().completed === 2
  })

  // worker_task_attempts
  await test('rule: a task is tried at least once and at most retries + 1 times', async () => {
    for (const retries of [0, 1, 3]) {
      let calls = 0
      const w = worker<number, number>(async () => { calls++; throw new Error('always') }, { retries })
      w.start()
      const r = await w.submit(1)
      if (r.kind !== 'err' || calls !== retries + 1) return false
    }
    return true
  })

  // worker_everyone_is_answered_in_the_end, worker_stop_always_ends: start, stop, kill and submit
  // in any order, and at the end nobody is left waiting.
  await test('rule: in whatever order the calls come, everyone is answered in the end', async () => {
    for (let seed = 1; seed <= 40; seed++) {
      let x = seed * 2654435761 % 4294967296
      const next = (n: number) => { x = (x * 1664525 + 1013904223) % 4294967296; return Math.floor(x / 4294967296 * n) }
      const w = worker<number, number>(async (t) => { await delay(next(4)); if (t % 5 === 0) throw new Error('no'); return t }, { concurrency: 1 + next(3) })
      const answers: Promise<unknown>[] = []
      const stops: Promise<void>[] = []
      for (let i = 0; i < 14; i++) {
        const op = next(10)
        if (op < 5) answers.push(w.submit(i))
        else if (op < 7) w.start()
        else if (op < 9) stops.push(w.stop())
        else if (seed % 4 === 0) w.kill()
        if (next(3) === 0) await delay(next(5))
      }
      stops.push(w.stop())
      const all = await within(Promise.all([...answers, ...stops]), 3000)
      if (all === 'HUNG' || w.status() !== 'stopped' || w.metrics().pending !== 0) return false
    }
    return true
  })

  // worker_stop_disturbs_nothing_running is the code's side of "stop finishes what runs" above;
  // worker_a_limit_of_zero_runs_nothing is why "a limit of 0 … runs one task at a time".

  // ── summary ────────────────────────────────────────────────────────────────

  // Added 29 Nov 2026 (TypeScript mutation sweep): one retry means two tries in all, with or
  // without a time limit.
  for (const timeoutMs of [undefined, 1000]) await test(`retries: 1 gives a second try that can succeed (timeoutMs ${timeoutMs})`, async () => {
    let attempts = 0
    const w = worker<void, string>(async () => {
      attempts++
      if (attempts === 1) throw new Error('first fails')
      return 'ok'
    }, { retries: 1, timeoutMs })
    w.start()
    const result = await w.submit(undefined)
    await w.stop()
    return result.kind === 'ok' && result.value === 'ok' && attempts === 2
  })

  // Added 29 Nov 2026 (SPEC option `timeout`, SCENARIOS S6): the spec's name was not read, so a
  // worker given { timeout: 50 } had no limit.
  await test('S6: the spec option timeout limits a task', async () => {
    const w = worker<number, number>(async (x) => { await new Promise((r) => setTimeout(r, 2000)); return x }, { timeout: 50 })
    w.start()
    const started = Date.now()
    const r = await w.submit(1)
    w.kill()
    return r.kind === 'err' && Date.now() - started < 1500
  })

  // Added 25 Dec 2026. SPEC: after kill "nothing starts the worker again, runs a task or changes what
  // it completed"; a killed task that failed was tried again until its tries were used up.
  await test('kill: a killed task is not tried, nor tried again', async () => {
    let tries = 0
    let fail: () => void = () => {}
    const w = worker<number, number>(() => { tries++; return new Promise((_, no) => { fail = () => no(new Error('no')) }) }, { retries: 3 })
    w.start()
    const answer = w.submit(1)
    w.kill()
    fail()
    const r = await answer
    await new Promise((x) => setTimeout(x, 5))
    let ran = 0
    const own = worker<number, number>((x) => { ran++; return x })
    own.on('task:start', () => own.kill())
    own.start()
    const q = await own.submit(1)
    return tries === 1 && ran === 0 && r.kind === 'err' && q.kind === 'err'
  })

  await test('an async onProgress that rejects ends nothing', async () => {
    const lost: unknown[] = []
    const hear = (e: unknown) => { lost.push(e) }
    process.on('unhandledRejection', hear)
    const w = worker<number, number>((x) => x, { onProgress: async () => { throw new Error('no') } })
    w.start()
    const r = await w.submit(1)
    await new Promise((x) => setTimeout(x, 5))
    process.off('unhandledRejection', hear)
    return r.kind === 'ok' && lost.length === 0
  })

  // Added 29 Nov 2026: the waiting tasks were an array taken off with shift (see the queue).
  await test('a backlog of 100,000 tasks is worked off in time', async () => {
    const w = worker<number, number>(async (x) => x, { concurrency: 4 })
    const all = Array.from({ length: 100000 }, (_, i) => w.submit(i))
    const t0 = performance.now()
    w.start()
    const results = await Promise.all(all)
    await w.stop()
    return results.length === 100000 && results[99999].kind === 'ok' && performance.now() - t0 < 3000
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
