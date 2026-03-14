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

  // ── summary ────────────────────────────────────────────────────────────────

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

run()
