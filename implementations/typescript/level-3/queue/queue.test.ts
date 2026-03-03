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

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

run()
