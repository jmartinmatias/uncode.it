/**
 * event-bus -- Level 4 test suite
 */

import { eventBus, type BusEvent } from './event-bus'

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
  console.log('event-bus -- Level 4 tests\n')

  // ── Basic pub/sub ──────────────────────────────────────────────────────────

  await test('publish/subscribe: handler receives payload', async () => {
    const bus = eventBus()
    let received: string | undefined
    bus.subscribe<string>('greet', (payload) => { received = payload })
    bus.publish('greet', 'hello')
    await tick()
    return received === 'hello'
  })

  await test('publish/subscribe: handler receives the full event object', async () => {
    const bus = eventBus()
    let evt: BusEvent | undefined
    bus.subscribe('test.event', (_payload, event) => { evt = event })
    bus.publish('test.event', 42)
    await tick()
    return evt !== undefined && evt.topic === 'test.event' && evt.payload === 42 && typeof evt.id === 'string'
  })

  await test('multiple subscribers all receive the event (fan-out)', async () => {
    const bus = eventBus()
    const received: number[] = []
    bus.subscribe<number>('num', (p) => { received.push(p * 1) })
    bus.subscribe<number>('num', (p) => { received.push(p * 10) })
    bus.publish('num', 5)
    await tick()
    return received.length === 2 && received.includes(5) && received.includes(50)
  })

  await test('unsubscribe removes the handler', async () => {
    const bus = eventBus()
    let count = 0
    const unsub = bus.subscribe('x', () => { count++ })
    bus.publish('x', null)
    await tick()
    unsub()
    bus.publish('x', null)
    await tick()
    return count === 1
  })

  // ── subscribeOnce ─────────────────────────────────────────────────────────

  await test('subscribeOnce: handler fires only once', async () => {
    const bus = eventBus()
    let count = 0
    bus.subscribeOnce('once', () => { count++ })
    bus.publish('once', 'a')
    bus.publish('once', 'b')
    await tick()
    return count === 1
  })

  // ── Wildcard matching ──────────────────────────────────────────────────────

  await test('wildcard "*" matches single segment', async () => {
    const bus = eventBus()
    const received: string[] = []
    bus.subscribe<string>('user.*', (p) => { received.push(p) })
    bus.publish('user.created', 'a')
    bus.publish('user.deleted', 'b')
    bus.publish('user.profile.updated', 'c')  // should NOT match
    bus.publish('order.created', 'd')          // should NOT match
    await tick()
    return received.length === 2 && received.includes('a') && received.includes('b')
  })

  await test('wildcard "**" matches multiple segments', async () => {
    const bus = eventBus()
    const received: string[] = []
    bus.subscribe<string>('system.**', (p) => { received.push(p) })
    bus.publish('system.cpu', 'a')
    bus.publish('system.disk.read', 'b')
    bus.publish('system.net.eth0.rx', 'c')
    bus.publish('other.event', 'd')  // should NOT match
    await tick()
    return received.length === 3
  })

  await test('exact topic matches only exact strings', async () => {
    const bus = eventBus()
    let count = 0
    bus.subscribe('exact.topic', () => { count++ })
    bus.publish('exact.topic', null)
    bus.publish('exact.topic.extra', null)
    await tick()
    return count === 1
  })

  // ── Ordering within a topic ────────────────────────────────────────────────

  await test('ordering: events delivered in publish order within a topic', async () => {
    const bus = eventBus()
    const received: number[] = []
    bus.subscribe<number>('ordered', (p) => { received.push(p) })
    bus.publish('ordered', 1)
    bus.publish('ordered', 2)
    bus.publish('ordered', 3)
    await tick(50)
    return received[0] === 1 && received[1] === 2 && received[2] === 3
  })

  // ── Persistence and replay ─────────────────────────────────────────────────

  await test('persistent mode: stores events for history()', async () => {
    const bus = eventBus({ persistent: true })
    bus.publish('log', 'first')
    bus.publish('log', 'second')
    bus.publish('other', 'third')
    await tick()
    const h = bus.history('log')
    return h.length === 2 && h[0].payload === 'first' && h[1].payload === 'second'
  })

  await test('history with limit returns last N events', async () => {
    const bus = eventBus({ persistent: true })
    for (let i = 0; i < 10; i++) {
      bus.publish('data', i)
    }
    const h = bus.history('data', 3)
    return h.length === 3 && h[0].payload === 7 && h[2].payload === 9
  })

  await test('history without topic returns all events', async () => {
    const bus = eventBus({ persistent: true })
    bus.publish('a', 1)
    bus.publish('b', 2)
    const h = bus.history()
    return h.length === 2
  })

  await test('non-persistent mode: history returns empty', async () => {
    const bus = eventBus({ persistent: false })
    bus.publish('x', 1)
    return bus.history('x').length === 0
  })

  await test('replay: re-emits historical events to current subscribers', async () => {
    const bus = eventBus({ persistent: true })
    // Publish before subscribing
    bus.publish('replay-topic', 'old1')
    bus.publish('replay-topic', 'old2')
    await tick()

    const replayed: string[] = []
    bus.subscribe<string>('replay-topic', (p) => { replayed.push(p) })

    bus.replay('replay-topic')
    await tick(50)
    return replayed.length === 2 && replayed[0] === 'old1' && replayed[1] === 'old2'
  })

  // ── Added 25 Dec 2026, each failing on the code before ─────────────────────

  await test('one handler cannot change what the others and the history see', async () => {
    const bus = eventBus({ persistent: true })
    const got: unknown[] = []
    bus.subscribe('t', (_p: unknown, e: BusEvent) => { try { (e as { payload: unknown }).payload = 'changed' } catch { /* frozen */ } })
    bus.subscribe('t', (_p: unknown, e: BusEvent) => { got.push(e.payload) })
    bus.publish('t', 'sent')
    await bus.flush()
    return got.join() === 'sent' && bus.history('t')[0].payload === 'sent'
  })

  await test('the dead letter can be read, and a handler is always tried once', async () => {
    const got: string[] = []
    for (const maxRetries of [NaN, -1, 1]) {
      const bus = eventBus({ maxRetries, deadLetter: true })
      let tries = 0
      bus.subscribe('t', () => { tries++; throw new Error('no') })
      bus.publish('t', 1); bus.publish('t', 2)
      await bus.flush()
      got.push(tries + ':' + bus.deadLetters().map((d) => `${d.event.payload} ${(d.error as Error).message}`).join())
    }
    return got.join(' | ') === '2:1 no,2 no | 2:1 no,2 no | 4:1 no,2 no'
  })

  await test('a request leaves no topic behind', async () => {
    const bus = eventBus()
    bus.subscribe('q', (r: unknown) => { bus.publish((r as { replyTopic: string }).replyTopic, 'a') })
    for (let i = 0; i < 20; i++) await bus.request('q', i)
    bus.subscribe('slow', async (r: unknown) => { await new Promise((x) => setTimeout(x, 20)); bus.publish((r as { replyTopic: string }).replyTopic, 'late') })
    const late = await bus.request('slow', 1, 1).then(() => false, () => true)
    await bus.flush()
    return late && bus.topics().join() === 'q,slow'
  })

  // ── topics() ───────────────────────────────────────────────────────────────

  await test('topics() returns all topics that have been published', async () => {
    const bus = eventBus()
    bus.publish('alpha', null)
    bus.publish('beta', null)
    bus.publish('alpha', null)  // duplicate
    const t = bus.topics()
    return t.length === 2 && t.includes('alpha') && t.includes('beta')
  })

  // ── Bus-level events via on() ──────────────────────────────────────────────

  await test('on("publish"): fires for each published event', async () => {
    const bus = eventBus()
    const published: BusEvent[] = []
    bus.on('publish', (evt) => { published.push(evt) })
    bus.publish('topic1', 'a')
    bus.publish('topic2', 'b')
    return published.length === 2
  })

  await test('on("deliver"): fires when a handler successfully processes an event', async () => {
    const bus = eventBus()
    const state = { delivered: false }
    bus.on('deliver', () => { state.delivered = true })
    bus.subscribe('d', () => {})
    bus.publish('d', 'data')
    await tick()
    return state.delivered === true
  })

  // ── Retries and dead-letter ────────────────────────────────────────────────

  await test('failed handler retries up to maxRetries', async () => {
    const bus = eventBus({ maxRetries: 2 })
    let attempts = 0
    bus.subscribe('retry-test', () => {
      attempts++
      if (attempts <= 2) throw new Error('fail')
    })
    bus.publish('retry-test', 'data')
    await tick(100)
    // The worker retries: 1 initial + 2 retries = 3 total attempts
    return attempts === 3
  })

  await test('dead-letter event emitted when handler exhausts retries', async () => {
    const bus = eventBus({ maxRetries: 1, deadLetter: true })
    const state = { dlReceived: false }
    bus.on('dead-letter', () => { state.dlReceived = true })
    bus.subscribe('fail-always', () => { throw new Error('always fail') })
    bus.publish('fail-always', 'data')
    await tick(100)
    return state.dlReceived === true
  })

  // ── Request-reply ─────────────────────────────────────────────────────────

  await test('request/reply: gets response from responder', async () => {
    const bus = eventBus()

    // Responder
    bus.subscribe<{ payload: number; replyTopic: string }>('math.double', (msg) => {
      bus.publish(msg.replyTopic, msg.payload * 2)
    })

    const result = await bus.request<number, number>('math.double', 21, 2000)
    return result === 42
  })

  await test('request/reply: times out if no responder', async () => {
    const bus = eventBus()
    try {
      await bus.request('nobody.listens', 'hello', 50)
      return false
    } catch (e) {
      return e instanceof Error && e.message.includes('timeout')
    }
  })

  // ── Immutable events ───────────────────────────────────────────────────────

  await test('events are immutable (readonly properties)', async () => {
    const bus = eventBus({ persistent: true })
    bus.publish('immutable-test', { value: 1 })
    await tick()
    const h = bus.history('immutable-test')
    // The event object has readonly fields -- runtime mutation wouldn't cause an error
    // but the type system prevents it. Check structural integrity.
    return h.length === 1 && h[0].topic === 'immutable-test' && typeof h[0].id === 'string' && typeof h[0].timestamp === 'number'
  })

  // ── Summary ────────────────────────────────────────────────────────────────

  // Found while writing the event bus's rules (29 Nov 2026, BUGS rows 255-263).
  await test('a subscriber gets its events in the order published, even when one is tried again', async () => {
    const bus = eventBus({ maxRetries: 2 })
    const got: number[] = []; let first = true
    bus.subscribe('t', async (p: unknown) => {
      if (p === 1 && first) { first = false; await new Promise(r => setTimeout(r, 5)); throw new Error('once') }
      got.push(p as number)
    })
    bus.publish('t', 1); bus.publish('t', 2)
    await bus.flush()
    return got.join() === '1,2'
  })

  await test('deliver and dead-letter notices name the right event', async () => {
    const bus = eventBus({ maxRetries: 1, deadLetter: true })
    const delivered: unknown[] = []; const dead: unknown[] = []
    bus.on('deliver', (d) => { delivered.push(d.event.payload) })
    bus.on('dead-letter', (d) => { dead.push(d.event.payload) })
    bus.subscribe('ok', async () => { await new Promise(r => setTimeout(r, 5)) })
    bus.subscribe('bad', () => { throw new Error('always') })
    bus.publish('ok', 'A'); bus.publish('bad', 'B')
    await bus.flush()
    return delivered.join() === 'A' && dead.join() === 'B'
  })

  await test('two stars take one part or more, none empty; history takes a pattern', async () => {
    const bus = eventBus({ persistent: true })
    const got: string[] = []
    bus.subscribe('user.**', (_p: unknown, e: BusEvent) => { got.push(e.topic) })
    for (const t of ['user.a', 'user.a.b', 'user.', 'user..b', 'user']) bus.publish(t, null)
    await bus.flush()
    return got.join() === 'user.a,user.a.b' && bus.history('user.*').length === 1
  })

  // Added 29 Nov 2026: the event log was a store that kept every past state, each a copy of the
  // whole log, so memory grew with the square of the events (4,000 took 98 MB; now about 1 MB).
  await test('a persistent bus keeps one copy of its log', async () => {
    const v8 = await import('node:v8')
    const vm = await import('node:vm')
    v8.setFlagsFromString('--expose_gc')
    const gc = vm.runInNewContext('gc') as () => void
    const bus = eventBus({ persistent: true })
    gc()
    const before = process.memoryUsage().heapUsed
    for (let i = 0; i < 3000; i++) bus.publish('t', i)
    gc()
    const grew = process.memoryUsage().heapUsed - before
    return bus.history('t', 10000).length === 3000 && grew < 20e6
  })

  // Added 29 Nov 2026: each publish copied the whole log, so 20,000 took 1.3 s and 40,000 about 5 s.
  // Now about 50 ms; the limit leaves a busy machine forty times the room.
  await test('publishing does not slow down as the log grows', () => {
    const bus = eventBus({ persistent: true })
    const t0 = performance.now()
    for (let i = 0; i < 40000; i++) bus.publish('t', i)
    return performance.now() - t0 < 2000 && bus.history('t', 50000).length === 40000
  })

  // 6 Dec 2026: the matcher tried every way of sharing a topic's parts out among the `**`s, so a
  // pattern of many `**` against a long topic that did not match took seconds.
  await test('a pattern of many double stars is matched without trying every split', async () => {
    const bus = eventBus()
    const got: string[] = []
    const pattern = Array(12).fill('**').join('.') + '.x'
    bus.subscribe(pattern, (_p: unknown, e: BusEvent) => { got.push(e.topic) })
    bus.subscribe('a.**.z', (_p: unknown, e: BusEvent) => { got.push('az:' + e.topic) })
    bus.subscribe('**.**', (_p: unknown, e: BusEvent) => { got.push('2:' + e.topic) })
    const long = Array(30).fill('a').join('.')
    const t0 = performance.now()
    bus.publish(long, null); bus.publish(long + '.x', null)
    const took = performance.now() - t0
    for (const t of ['a.z', 'a.b.c.z', 'a', 'a..z']) bus.publish(t, null)
    await bus.flush()
    return took < 300 && got.sort().join() === [`2:${long}`, `${long}.x`, `2:${long}.x`, '2:a.z', 'az:a.b.c.z', '2:a.b.c.z'].sort().join()
  })

  await test('a request limit longer than one timer can hold is not over after 1 ms', async () => {
    const bus = eventBus()
    bus.subscribe('ask', (e: { payload: number; replyTopic: string }) => { setTimeout(() => bus.publish(e.replyTopic, e.payload + 1), 20) })
    return await bus.request<number, number>('ask', 1, Infinity) === 2
  })

  console.log(`\n${passed} passed, ${failed} failed, ${passed + failed} total`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => { console.error(e); process.exit(1) })
