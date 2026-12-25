/**
 * queue — Level 3 test suite
 */

import { queue } from './queue'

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

function tick(ms = 10): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, ms))
}

async function run() {
  // ── Push / consume basic ─────────────────────────────────────────────────
  await test('push/consume basic: message is delivered to handler', async () => {
    const q = queue<string>({ retryDelayMs: 0 })
    let received: string | undefined
    q.consume(msg => { received = msg })
    q.push('hello')
    await tick()
    return received === 'hello'
  })

  // ── FIFO order ────────────────────────────────────────────────────────────
  await test('FIFO: messages consumed in push order', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const received: number[] = []
    q.consume(msg => { received.push(msg) })
    q.push(1)
    q.push(2)
    q.push(3)
    await tick(30)
    return received.length === 3 && received[0] === 1 && received[1] === 2 && received[2] === 3
  })

  // ── Retry on handler failure ──────────────────────────────────────────────
  await test('retry: handler failure retries up to maxRetries', async () => {
    const q = queue<string>({ maxRetries: 2, retryDelayMs: 0 })
    let attempts = 0
    const retryEvents: number[] = []

    q.on('retry', () => retryEvents.push(1))
    q.consume(msg => {
      attempts++
      if (attempts < 3) throw new Error('not yet')
    })
    q.push('x')
    await tick(50)
    return attempts === 3 && retryEvents.length === 2
  })

  // ── Dead-letter after max retries ────────────────────────────────────────
  await test('dead-letter: message moved after exceeding maxRetries', async () => {
    const q = queue<string>({ maxRetries: 2, retryDelayMs: 0 })
    const deadEvents: string[] = []

    q.on('dead-letter', (msg) => deadEvents.push(msg as string))
    q.consume(() => { throw new Error('always fail') })
    q.push('dead-msg')
    await tick(50)

    const dl = q.deadLetter()
    return dl.length === 1 && dl[0] === 'dead-msg' && deadEvents.length === 1
  })

  // ── Pause stops consumption ───────────────────────────────────────────────
  await test('pause stops consumption, resume restarts it', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const received: number[] = []

    q.consume(msg => { received.push(msg) })
    q.push(1)
    await tick()

    q.pause()
    q.push(2)
    await tick(20)
    const afterPause = received.length

    q.resume()
    await tick(20)

    return afterPause === 1 && received.length === 2
  })

  // ── drain resolves when queue empties ────────────────────────────────────
  await test('drain resolves when queue empties', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const received: number[] = []

    q.consume(msg => { received.push(msg) })
    q.push(1)
    q.push(2)
    q.push(3)

    await q.drain()
    return received.length === 3
  })

  // ── Multiple consumers round-robin ───────────────────────────────────────
  await test('multiple consumers: round-robin distribution', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const c1: number[] = []
    const c2: number[] = []

    q.consume(msg => { c1.push(msg) })
    q.consume(msg => { c2.push(msg) })

    for (let i = 1; i <= 4; i++) q.push(i)
    await tick(50)

    // Each consumer should have gotten roughly half
    return c1.length === 2 && c2.length === 2
  })

  // ── maxSize rejects when full ─────────────────────────────────────────────
  await test('maxSize: throws when queue is full', async () => {
    const q = queue<number>({ maxSize: 2, retryDelayMs: 0 })
    // No consumer — queue won't drain
    q.push(1)
    q.push(2)
    let threw = false
    try {
      q.push(3)
    } catch (_) {
      threw = true
    }
    return threw
  })

  // ── peek / size / clear ───────────────────────────────────────────────────
  await test('peek / size / clear work correctly', async () => {
    const q = queue<string>({ retryDelayMs: 0 })
    // No consumer so items stay
    q.push('a')
    q.push('b')
    const peeked = q.peek()
    const sz = q.size()
    q.clear()
    return peeked === 'a' && sz === 2 && q.size() === 0
  })

  // ── Events: push, drain ───────────────────────────────────────────────────
  await test('push event fires for each pushed message', async () => {
    const q = queue<string>({ retryDelayMs: 0 })
    const pushEvents: string[] = []
    q.on('push', (msg) => pushEvents.push(msg as string))
    q.push('x')
    q.push('y')
    return pushEvents.length === 2 && pushEvents[0] === 'x' && pushEvents[1] === 'y'
  })

  await test('drain event fires when queue empties', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    let drained = false
    q.on('drain', () => { drained = true })
    q.consume(() => { /* success */ })
    q.push(1)
    await tick(20)
    return drained
  })

  // ── pushBatch ─────────────────────────────────────────────────────────────
  await test('pushBatch pushes multiple messages', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const received: number[] = []
    q.consume(msg => { received.push(msg) })
    q.pushBatch([10, 20, 30])
    await tick(30)
    return received.length === 3 && received[0] === 10
  })

  // ── Rules proved in Lean (proofs/lean/Uncode/Level3.lean, queue) ─────────
  // The rules are proved on a model; these tests check this code against them.

  // queue_every_message_ends_in_one_place, queue_attempts_per_message,
  // queue_dead_letter_was_tried_every_time
  await test('rule: every message ends consumed or dead, never both; attempts stay in bounds', async () => {
    const maxRetries = 2
    const q = queue<number>({ maxRetries, retryDelayMs: 0 })
    const tries = new Map<number, number>()
    const consumed: number[] = []
    q.on('consume', m => { consumed.push(m) })
    // message n succeeds on its n-th attempt; 4 and 5 never get that many
    q.consume(m => {
      const n = (tries.get(m) ?? 0) + 1
      tries.set(m, n)
      if (n < m) throw new Error('not yet')
    })
    q.pushBatch([1, 2, 3, 4, 5])
    await q.drain()
    const dead = q.deadLetter()
    const all = [...consumed, ...dead].sort()
    const once = all.length === 5 && all.every((v, i) => v === i + 1)
    const bounds = [1, 2, 3, 4, 5].every(m => {
      const n = tries.get(m) ?? 0
      return n >= 1 && n <= maxRetries + 1
    })
    const deadTriedAll = dead.every(m => tries.get(m) === maxRetries + 1)
    const firstTry = tries.get(1) === 1
    return once && bounds && deadTriedAll && firstTry &&
      consumed.join() === '1,2,3' && dead.join() === '4,5'
  })

  // queue_keeps_the_order, queue_nothing_fails
  await test('rule: when nothing fails, every message is consumed once, in order', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    const got: number[] = []
    q.consume(m => { got.push(m) })
    const sent = Array.from({ length: 50 }, (_, i) => i)
    q.pushBatch(sent)
    await q.drain()
    return got.join() === sent.join() && q.deadLetter().length === 0
  })

  // queue_keeps_the_order with failures: a message that is retried keeps its place
  await test('rule: a retried message keeps its place in the order', async () => {
    const q = queue<number>({ maxRetries: 3, retryDelayMs: 5 })
    const got: number[] = []
    let failedOnce = false
    q.on('consume', m => { got.push(m) })
    q.consume(m => {
      if (m === 1 && !failedOnce) { failedOnce = true; throw new Error('once') }
    })
    q.pushBatch([1, 2, 3])
    await q.drain()
    return got.join() === '1,2,3'
  })

  // found by reading: drain returned while a message was still being handled
  await test('drain waits for the message being handled', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    let finished = false
    q.consume(async () => { await tick(60); finished = true })
    q.push(1)
    await tick(10)
    await q.drain()
    return finished
  })

  // found by reading: drain returned while a message was waiting for its retry
  await test('drain waits for a message that is waiting to be retried', async () => {
    const q = queue<number>({ maxRetries: 1, retryDelayMs: 60 })
    let calls = 0
    q.consume(() => { calls++; if (calls === 1) throw new Error('once') })
    q.push(1)
    await tick(10)
    await q.drain()
    return calls === 2 && q.deadLetter().length === 0
  })

  // found by reading: clear during a retry wait did not stop the retries
  await test('clear drops a message that is waiting to be retried', async () => {
    const q = queue<number>({ maxRetries: 2, retryDelayMs: 40 })
    let calls = 0
    q.consume(() => { calls++; throw new Error('always') })
    q.push(1)
    await tick(10)
    q.clear()
    await tick(200)
    return calls === 1 && q.deadLetter().length === 0 && q.size() === 0
  })

  // found by reading: a batch over the limit left the first part in the queue
  await test('pushBatch over the limit adds nothing', async () => {
    const q = queue<number>({ maxSize: 3 })
    q.pause()
    q.push(1)
    let threw = false
    try { q.pushBatch([2, 3, 4]) } catch { threw = true }
    return threw && q.size() === 1
  })

  // found by reading: an endless retry delay was cut to one millisecond
  await test('an endless retry delay does not retry at once', async () => {
    const q = queue<number>({ maxRetries: 2, retryDelayMs: Infinity })
    let calls = 0
    q.consume(() => { calls++; throw new Error('always') })
    q.push(1)
    await tick(60)
    q.clear()
    return calls === 1
  })

  // ── The queue as a machine (qm* in Level3.lean) ───────────────────────────
  // The tests above named "drain waits…", "clear drops…", "pushBatch over the limit…" and
  // "a retried message keeps its place" are the code's side of queue_not_drained_while_a_message_is_out,
  // queue_cleared_message_never_comes_back, queue_batch_is_all_or_nothing and
  // queue_retried_message_keeps_its_place.

  // queue_at_most_one_over_the_limit, queue_one_over_the_limit_can_happen. Found by the Lean
  // model, not by reading: the limit is checked when a message is pushed, not when one comes
  // back for its retry.
  await test('rule: the size limit holds up to one, and one over does happen', async () => {
    const q = queue<number>({ maxSize: 1, maxRetries: 1, retryDelayMs: 40 })
    let first = true
    const got: number[] = []
    q.on('consume', m => { got.push(m) })
    q.consume(m => { if (m === 7 && first) { first = false; throw new Error('once') } })
    q.push(7)
    await tick(10)            // 7 is out, waiting for its retry: the line is empty
    q.push(8)                 // so 8 is accepted
    let refused = false
    try { q.push(9) } catch { refused = true }   // and the line is full again
    q.pause()
    await tick(80)            // 7 comes back to the front of a full line
    const over = q.size()
    q.resume()
    await q.drain()
    return refused && over === 2 && got.join() === '7,8' && q.deadLetter().length === 0
  })

  // Added 29 Nov 2026 (TypeScript mutation sweep): with exponential backoff the first retry waits
  // retryDelayMs, not four times it.
  await test('exponential backoff: the first retry waits retryDelayMs', async () => {
    const q = queue<string>({ maxRetries: 2, retryDelayMs: 100, backoff: 'exponential' })
    const times: number[] = []
    q.consume(() => {
      times.push(Date.now())
      if (times.length < 2) throw new Error('once')
    })
    q.push('x')
    await tick(700)
    const gap = times.length === 2 ? times[1] - times[0] : -1
    return gap >= 90 && gap < 300
  })

  // Added 29 Nov 2026: the emitter's rule (level 2), for consumers: unsubscribing touches no one
  // else, and doing it twice changes nothing more.
  await test('one consumer unsubscribe called twice leaves the other consumer', async () => {
    const q = queue<string>({ retryDelayMs: 0 })
    const got: string[] = []
    const f = (m: string) => { got.push(m) }
    const u = q.consume(f); q.consume(f); u(); u()
    q.push('m')
    await tick(50)
    return got.length === 1 && got[0] === 'm'
  })

  // Added 29 Nov 2026: the line was an array, and an array's shift moves every element once there are
  // more than about 16,000, so a backlog of 100,000 took seconds to work off. Now well under one.
  await test('a backlog of 100,000 is worked off in time', async () => {
    const q = queue<number>({ retryDelayMs: 0 })
    for (let i = 0; i < 100000; i++) q.push(i)
    let n = 0
    const t0 = performance.now()
    q.consume(() => { n++ })
    await q.drain()
    return n === 100000 && performance.now() - t0 < 3000
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
