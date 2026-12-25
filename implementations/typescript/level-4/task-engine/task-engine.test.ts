/**
 * task-engine -- Level 4 test suite
 */

import { taskEngine, type WorkflowStatus } from './task-engine'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`  PASS  ${name}`) }
    else    { failed++; console.log(`  FAIL  ${name}`) }
  } catch (e) {
    failed++; console.log(`  FAIL  ${name} -- threw: ${e}`)
  }
}

function tick(ms = 20): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function run() {
  console.log('task-engine -- Level 4 tests\n')

  // ── Define and run a simple linear workflow ────────────────────────────────

  await test('simple linear workflow: runs steps in order', async () => {
    const engine = taskEngine()
    engine.define('add-pipeline', [
      { name: 'step1', fn: (input) => ({ value: (input.x as number) + 1 }) },
      { name: 'step2', fn: (input) => ({ value: ((input.step1 as Record<string, number>).value) + 10 }), dependsOn: ['step1'] },
    ])
    const result = await engine.run('add-pipeline', { x: 5 })
    return result.kind === 'ok' && (result.value as Record<string, number>).value === 16
  })

  // ── DAG with dependencies ──────────────────────────────────────────────────

  await test('DAG: steps with dependencies wait for their deps', async () => {
    const engine = taskEngine()
    const order: string[] = []

    engine.define('dag', [
      { name: 'a', fn: async () => { order.push('a'); return 'A' } },
      { name: 'b', fn: async () => { order.push('b'); return 'B' } },
      { name: 'c', fn: async (input) => { order.push('c'); return `${input.a}-${input.b}` }, dependsOn: ['a', 'b'] },
    ])

    const result = await engine.run('dag', {})
    // a and b can run in parallel (same layer), c runs after both
    return result.kind === 'ok'
      && order.includes('a')
      && order.includes('b')
      && order.indexOf('c') === 2
      && result.value === 'A-B'
  })

  // ── Parallel execution ────────────────────────────────────────────────────

  await test('parallel: independent steps run concurrently', async () => {
    const engine = taskEngine({ concurrency: 4 })
    const startTimes: Record<string, number> = {}
    const endTimes: Record<string, number> = {}

    engine.define('parallel-test', [
      {
        name: 'slow1',
        fn: async () => {
          startTimes.slow1 = Date.now()
          await tick(30)
          endTimes.slow1 = Date.now()
          return 'done1'
        },
      },
      {
        name: 'slow2',
        fn: async () => {
          startTimes.slow2 = Date.now()
          await tick(30)
          endTimes.slow2 = Date.now()
          return 'done2'
        },
      },
    ])

    const result = await engine.run('parallel-test', {})
    // Both started approximately at the same time (concurrently)
    const startDiff = Math.abs((startTimes.slow1 || 0) - (startTimes.slow2 || 0))
    return result.kind === 'ok' && startDiff < 25
  })

  // ── Retries ────────────────────────────────────────────────────────────────

  await test('retries: step retries on failure up to N times then succeeds', async () => {
    const engine = taskEngine({ retries: 2 })
    let attempts = 0

    engine.define('retry-ok', [
      {
        name: 'flaky',
        fn: async () => {
          attempts++
          if (attempts < 3) throw new Error('flaky')
          return 'recovered'
        },
      },
    ])

    const result = await engine.run('retry-ok', {})
    return result.kind === 'ok' && result.value === 'recovered' && attempts === 3
  })

  await test('retries: exhausted retries cause workflow failure', async () => {
    const engine = taskEngine({ retries: 1 })

    engine.define('retry-fail', [
      {
        name: 'always-fail',
        fn: async () => { throw new Error('permanent') },
      },
    ])

    const result = await engine.run('retry-fail', {})
    return result.kind === 'err'
  })

  // ── Workflow failure propagation ───────────────────────────────────────────

  await test('workflow fails when a step fails (no retries)', async () => {
    const engine = taskEngine({ retries: 0 })

    engine.define('fail-wf', [
      { name: 'ok-step', fn: async () => 'ok' },
      { name: 'bad-step', fn: async () => { throw new Error('boom') }, dependsOn: ['ok-step'] },
    ])

    const result = await engine.run('fail-wf', {})
    return result.kind === 'err' && result.error.message === 'boom'
  })

  // ── Events ─────────────────────────────────────────────────────────────────

  await test('events: step:start and step:complete fire for each step', async () => {
    const engine = taskEngine()
    const events: string[] = []

    engine.on('step:start', (d) => { events.push(`start:${d.step}`) })
    engine.on('step:complete', (d) => { events.push(`complete:${d.step}`) })

    engine.define('event-wf', [
      { name: 's1', fn: async () => 1 },
      { name: 's2', fn: async () => 2, dependsOn: ['s1'] },
    ])

    await engine.run('event-wf', {})
    return events.includes('start:s1')
      && events.includes('complete:s1')
      && events.includes('start:s2')
      && events.includes('complete:s2')
  })

  await test('events: workflow:complete fires on success', async () => {
    const engine = taskEngine()
    let completeFired = false

    engine.on('workflow:complete', () => { completeFired = true })
    engine.define('complete-wf', [
      { name: 'a', fn: async () => 'done' },
    ])

    await engine.run('complete-wf', {})
    return completeFired
  })

  await test('events: workflow:failed fires on failure', async () => {
    const engine = taskEngine()
    let failFired = false

    engine.on('workflow:failed', () => { failFired = true })
    engine.define('fail-ev-wf', [
      { name: 'a', fn: async () => { throw new Error('err') } },
    ])

    await engine.run('fail-ev-wf', {})
    return failFired
  })

  // ── Human-in-the-loop ──────────────────────────────────────────────────────

  await test('human step: workflow waits for inject()', async () => {
    const engine = taskEngine()
    let waitingFired = false

    engine.on('waiting', (d) => {
      waitingFired = true
      // Simulate a human providing input after a brief delay
      setTimeout(() => {
        engine.inject(d.workflowId, d.step, { approved: true })
      }, 30)
    })

    engine.define('approval-wf', [
      { name: 'prepare', fn: async () => ({ doc: 'draft' }) },
      { name: 'review', type: 'human', dependsOn: ['prepare'] },
      {
        name: 'finalize',
        fn: async (input) => {
          const review = input.review as Record<string, boolean>
          return review.approved ? 'published' : 'rejected'
        },
        dependsOn: ['review'],
      },
    ])

    const result = await engine.run('approval-wf', {})
    return result.kind === 'ok' && result.value === 'published' && waitingFired
  })

  // ── Added 25 Dec 2026, each failing on the code before ─────────────────────

  await test('cancel: a step that fails is not tried again', async () => {
    const engine = taskEngine({ retries: 3 })
    let tries = 0
    let fail: () => void = () => {}
    engine.define('w', [{ name: 'a', fn: () => { tries++; return new Promise((_, no) => { fail = () => no(new Error('no')) }) } }])
    const run = engine.run('w', {})
    engine.cancel(engine.list()[0].id)
    fail()
    await run
    await new Promise((r) => setTimeout(r, 5))
    return tries === 1 && engine.list()[0].state === 'cancelled'
  })

  await test('pause: a run whose last step ends has completed, or failed', async () => {
    const states: string[] = []
    for (const good of [true, false]) {
      const engine = taskEngine()
      let end: () => void = () => {}
      engine.define('w', [{ name: 'a', fn: () => new Promise((yes, no) => { end = () => good ? yes(1) : no(new Error('no')) }) }])
      const run = engine.run('w', {})
      engine.pause(engine.list()[0].id)
      end()
      await run
      states.push(engine.list()[0].state)
    }
    return states.join() === 'completed,failed'
  })

  await test('a workflow of no steps succeeds', async () => {
    const engine = taskEngine()
    engine.define('w', [])
    return (await engine.run('w', {})).kind === 'ok'
  })

  // ── Cancel ─────────────────────────────────────────────────────────────────

  await test('cancel: stops workflow execution', async () => {
    const engine = taskEngine()

    engine.define('cancel-wf', [
      {
        name: 'slow',
        fn: async () => {
          await tick(200)
          return 'should not finish'
        },
      },
    ])

    // Start workflow but don't await yet
    const resultPromise = engine.run('cancel-wf', {})

    // Find the workflow id and cancel it
    await tick(10)
    const workflows = engine.list({ name: 'cancel-wf' })
    if (workflows.length === 0) return false

    engine.cancel(workflows[0].id)
    const result = await resultPromise
    return result.kind === 'err' && result.error.message === 'Workflow cancelled'
  })

  // ── Pause / Resume ─────────────────────────────────────────────────────────

  await test('pause/resume: pauses between layers, resumes on resume()', async () => {
    const engine = taskEngine()
    const order: string[] = []

    engine.define('pause-wf', [
      { name: 'a', fn: async () => { order.push('a'); return 1 } },
      { name: 'b', fn: async () => { order.push('b'); return 2 }, dependsOn: ['a'] },
    ])

    const resultPromise = engine.run('pause-wf', {})

    // Wait for step a to complete, then pause before step b
    await tick(30)

    const workflows = engine.list({ name: 'pause-wf' })
    if (workflows.length === 0) return false
    const wfId = workflows[0].id

    engine.pause(wfId)
    await tick(50)

    // Workflow should be paused, step b should not have run yet
    const statusBefore = engine.runId(wfId)
    // Resume
    engine.resume(wfId)

    const result = await resultPromise
    return result.kind === 'ok' && order.includes('a') && order.includes('b')
  })

  // ── runId ──────────────────────────────────────────────────────────────────

  await test('runId: returns workflow status by id', async () => {
    const engine = taskEngine()
    engine.define('status-wf', [
      { name: 'x', fn: async () => 42 },
    ])

    const resultPromise = engine.run('status-wf', {})
    await tick(5)
    const workflows = engine.list()
    if (workflows.length === 0) return false

    const status = engine.runId(workflows[0].id)
    await resultPromise
    return status !== undefined && status.name === 'status-wf'
  })

  // ── list with filter ───────────────────────────────────────────────────────

  await test('list: filters by name', async () => {
    const engine = taskEngine()
    engine.define('wf-a', [{ name: 'x', fn: async () => 1 }])
    engine.define('wf-b', [{ name: 'y', fn: async () => 2 }])

    const p1 = engine.run('wf-a', {})
    const p2 = engine.run('wf-b', {})
    await Promise.all([p1, p2])

    const filtered = engine.list({ name: 'wf-a' })
    return filtered.length === 1 && filtered[0].name === 'wf-a'
  })

  // ── Undefined workflow ─────────────────────────────────────────────────────

  await test('running undefined workflow returns Err', async () => {
    const engine = taskEngine()
    const result = await engine.run('nonexistent', {})
    return result.kind === 'err' && result.error.message.includes('not defined')
  })

  // ── DAG validation ─────────────────────────────────────────────────────────

  await test('define: rejects cycle in DAG', async () => {
    const engine = taskEngine()
    try {
      engine.define('cycle', [
        { name: 'a', fn: async () => 1, dependsOn: ['b'] },
        { name: 'b', fn: async () => 2, dependsOn: ['a'] },
      ])
      return false
    } catch (e) {
      return e instanceof Error && e.message.includes('Cycle')
    }
  })

  await test('define: rejects unknown dependency', async () => {
    const engine = taskEngine()
    try {
      engine.define('bad-dep', [
        { name: 'a', fn: async () => 1, dependsOn: ['nonexistent'] },
      ])
      return false
    } catch (e) {
      return e instanceof Error && e.message.includes('unknown step')
    }
  })

  // ── Step output flows to dependents ────────────────────────────────────────

  await test('step output is available to dependent steps via input', async () => {
    const engine = taskEngine()
    engine.define('data-flow', [
      { name: 'fetch', fn: async () => ({ items: [1, 2, 3] }) },
      {
        name: 'process',
        fn: async (input) => {
          const data = input.fetch as { items: number[] }
          return data.items.reduce((a: number, b: number) => a + b, 0)
        },
        dependsOn: ['fetch'],
      },
    ])

    const result = await engine.run('data-flow', {})
    return result.kind === 'ok' && result.value === 6
  })

  // ── Persistence ────────────────────────────────────────────────────────────

  await test('persistent mode: workflow status retrievable via runId after completion', async () => {
    const engine = taskEngine({ persistence: true })
    engine.define('persist-wf', [
      { name: 'a', fn: async () => 'persisted' },
    ])

    const resultPromise = engine.run('persist-wf', {})
    await tick(5)
    const workflows = engine.list()
    const wfId = workflows[workflows.length - 1].id
    await resultPromise

    const status = engine.runId(wfId)
    return status !== undefined && status.state === 'completed'
  })

  // ── Multiple independent steps (fan-out/fan-in) ────────────────────────────

  await test('fan-out/fan-in: multiple independent steps feed into a joiner', async () => {
    const engine = taskEngine()
    engine.define('fan', [
      { name: 'left', fn: async () => 10 },
      { name: 'right', fn: async () => 20 },
      {
        name: 'join',
        fn: async (input) => (input.left as number) + (input.right as number),
        dependsOn: ['left', 'right'],
      },
    ])

    const result = await engine.run('fan', {})
    return result.kind === 'ok' && result.value === 30
  })

  // ── Single step workflow ───────────────────────────────────────────────────

  await test('single step workflow works', async () => {
    const engine = taskEngine()
    engine.define('single', [
      { name: 'only', fn: async (input) => (input.n as number) * 2 },
    ])
    const result = await engine.run('single', { n: 21 })
    return result.kind === 'ok' && result.value === 42
  })

  // ── Summary ────────────────────────────────────────────────────────────────

  // Found while writing the task engine's rules (29 Nov 2026, BUGS rows 246-253).
  await test('concurrency is honoured', async () => {
    let running = 0; let most = 0
    const e = taskEngine({ concurrency: 2 })
    const slow = async () => { running++; most = Math.max(most, running); await new Promise(r => setTimeout(r, 10)); running--; return 1 }
    e.define('w', [1, 2, 3, 4, 5].map(i => ({ name: `s${i}`, fn: slow })))
    const r = await e.run('w', {})
    return r.kind === 'ok' && most === 2
  })

  await test('a step gets the workflow input and its own dependencies only', async () => {
    let seen: Record<string, unknown> = {}
    const e = taskEngine()
    e.define('w', [
      { name: 'a', fn: () => 'A' },
      { name: 'b', fn: () => 'B' },
      { name: 'c', dependsOn: ['a'], fn: (input) => { seen = input; return 'C' } },
    ])
    await e.run('w', { x: 1 })
    return JSON.stringify(seen) === JSON.stringify({ x: 1, a: 'A' })
  })

  await test('two steps with one name are refused', async () => {
    try { taskEngine().define('w', [{ name: 'a', fn: () => 1 }, { name: 'a', fn: () => 2 }]); return false } catch { return true }
  })

  await test('once a step has failed no other starts, and the result waits for the running ones', async () => {
    const ran: string[] = []
    const e = taskEngine({ concurrency: 1 })
    e.define('w', [
      { name: 'a', fn: () => { throw new Error('first') } },
      { name: 'b', fn: () => { ran.push('b'); return 1 } },
    ])
    const r = await e.run('w', {})
    return r.kind === 'err' && ran.length === 0
  })

  // Added 29 Nov 2026 (TypeScript mutation sweep): nothing filtered the list by state.
  await test('list: filters by state', async () => {
    const engine = taskEngine()
    engine.define('ok-wf', [{ name: 'x', fn: async () => 1 }])
    engine.define('bad-wf', [{ name: 'y', fn: async () => { throw new Error('no') } }])
    await engine.run('ok-wf', {})
    await engine.run('bad-wf', {})
    const all = engine.list()
    const st = all.find(w => w.name === 'ok-wf')?.state
    const only = engine.list({ state: st })
    return all.length === 2 && only.length === 1 && only[0].name === 'ok-wf'
  })

  // 6 Dec 2026: retries of -1 made no try at all, and the workflow failed with "Error: undefined"
  // without having run its step.
  await test('retries below zero count as none, and a concurrency below 1 as 1', async () => {
    let ok = true
    for (const cfg of [{ retries: -1 }, { retries: -5, concurrency: 0 }, { concurrency: -2 }, { retries: NaN, concurrency: NaN }]) {
      let good = 0, bad = 0
      const e = taskEngine(cfg)
      e.define('w', [{ name: 'a', fn: () => { good++; return 'done' } }, { name: 'b', fn: () => 2 }])
      e.define('f', [{ name: 'a', fn: () => { bad++; throw new Error('no') } }])
      const r = await Promise.race([e.run('w', {}), new Promise<{ kind: string }>((res) => setTimeout(() => res({ kind: 'hung' }), 1000))])
      const f = await e.run('f', {})
      ok = ok && r.kind === 'ok' && good === 1 && f.kind === 'err' && bad === 1
    }
    return ok
  })

  console.log(`\n${passed} passed, ${failed} failed, ${passed + failed} total`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => { console.error(e); process.exit(1) })
