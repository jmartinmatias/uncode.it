/**
 * store — Level 3 Tests
 * Custom test runner (no external test framework).
 */

import { store, lens } from './store'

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

async function run() {
  console.log('\nstore — Level 3\n')

  // ── get / set ──────────────────────────────────────────────────────────────

  await test('get returns initial state', () => {
    const s = store({ count: 0 })
    return s.get().count === 0
  })

  await test('set replaces state', () => {
    const s = store({ count: 0 })
    s.set({ count: 42 })
    return s.get().count === 42
  })

  await test('set is immutable (original object not referenced)', () => {
    const initial = { count: 0, name: 'test' }
    const s = store(initial)
    s.set({ count: 1, name: 'updated' })
    return initial.count === 0 // original untouched
  })

  // ── update ─────────────────────────────────────────────────────────────────

  await test('update with fn transforms state', () => {
    const s = store({ count: 5 })
    s.update(st => ({ ...st, count: st.count + 1 }))
    return s.get().count === 6
  })

  await test('update with lens and fn does focused update', () => {
    const countLens = lens<{ count: number; name: string }, number>(
      s => s.count,
      (s, a) => ({ ...s, count: a })
    )
    const s = store({ count: 5, name: 'hello' })
    s.update(countLens, n => n * 2)
    return s.get().count === 10 && s.get().name === 'hello'
  })

  await test('get with lens returns focused value', () => {
    const nameLens = lens<{ count: number; name: string }, string>(
      s => s.name,
      (s, a) => ({ ...s, name: a })
    )
    const s = store({ count: 1, name: 'Alice' })
    return s.get(nameLens) === 'Alice'
  })

  // ── subscribe ──────────────────────────────────────────────────────────────

  await test('subscribe is notified on set', () => {
    const s = store({ count: 0 })
    let calls = 0
    let last: { count: number } | null = null
    s.subscribe(st => { calls++; last = st })
    s.set({ count: 99 })
    return calls === 1 && last !== null && (last as { count: number }).count === 99
  })

  await test('subscribe is notified on update', () => {
    const s = store({ count: 0 })
    let calls = 0
    s.subscribe(() => calls++)
    s.update(st => ({ ...st, count: 1 }))
    s.update(st => ({ ...st, count: 2 }))
    return calls === 2
  })

  await test('unsubscribe stops notifications', () => {
    const s = store({ count: 0 })
    let calls = 0
    const unsub = s.subscribe(() => calls++)
    s.set({ count: 1 })
    unsub()
    s.set({ count: 2 })
    s.set({ count: 3 })
    return calls === 1
  })

  // ── select ─────────────────────────────────────────────────────────────────

  await test('select returns derived stream with current value', () => {
    const s = store({ count: 5, name: 'x' })
    const countStream = s.select(st => st.count)
    return countStream.get() === 5
  })

  await test('select deduplicates: only emits when value changes', () => {
    const s = store({ count: 0, other: 'a' })
    const countStream = s.select(st => st.count)
    let emissions = 0
    countStream.subscribe(() => emissions++)
    s.set({ count: 0, other: 'b' }) // count unchanged → no emission
    s.set({ count: 1, other: 'b' }) // count changed → emission
    s.set({ count: 1, other: 'c' }) // count unchanged → no emission
    return emissions === 1
  })

  await test('select derived subscriber receives new value', () => {
    const s = store({ x: 10 })
    const xStream = s.select(st => st.x)
    let last = -1
    xStream.subscribe(v => { last = v })
    s.set({ x: 99 })
    return last === 99
  })

  // ── transaction ────────────────────────────────────────────────────────────

  await test('transaction batches into a single subscriber notification', () => {
    const s = store({ a: 0, b: 0 })
    let calls = 0
    s.subscribe(() => calls++)
    s.transaction(st => ({ ...st, a: 1, b: 2 }))
    return calls === 1 && s.get().a === 1 && s.get().b === 2
  })

  // ── history / undo / redo ──────────────────────────────────────────────────

  await test('history returns all past states', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    s.set({ v: 2 })
    const h = s.history()
    return h.length === 3 && h[0].v === 0 && h[1].v === 1 && h[2].v === 2
  })

  await test('undo goes to previous state', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    s.set({ v: 2 })
    s.undo()
    return s.get().v === 1
  })

  await test('redo goes forward after undo', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    s.set({ v: 2 })
    s.undo()
    s.redo()
    return s.get().v === 2
  })

  await test('undo does nothing at beginning of history', () => {
    const s = store({ v: 0 })
    s.undo()
    return s.get().v === 0
  })

  await test('redo does nothing at end of history', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    s.redo()
    return s.get().v === 1
  })

  await test('new set after undo truncates redo history', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    s.set({ v: 2 })
    s.undo()          // back to v=1
    s.set({ v: 99 }) // branch off — redo stack truncated
    s.redo()          // nothing to redo
    return s.get().v === 99 && s.history().length === 3
  })

  await test('undo notifies subscribers', () => {
    const s = store({ v: 0 })
    s.set({ v: 1 })
    let last = -1
    s.subscribe(st => { last = st.v })
    s.undo()
    return last === 0
  })

  // ── computed ───────────────────────────────────────────────────────────────

  await test('computed returns derived value', () => {
    const s = store({ count: 4 })
    const doubled = s.computed('doubled', st => st.count * 2)
    return doubled() === 8
  })

  await test('computed is cached (same reference on same state)', () => {
    let computeCalls = 0
    const s = store({ count: 4 })
    const doubledFn = s.computed('doubled', st => { computeCalls++; return st.count * 2 })
    doubledFn()
    doubledFn()
    doubledFn()
    return computeCalls === 1
  })

  await test('computed recalculates after state change', () => {
    const s = store({ count: 4 })
    const doubled = s.computed('doubled', st => st.count * 2)
    const v1 = doubled()
    s.set({ count: 10 })
    const v2 = doubled()
    return v1 === 8 && v2 === 20
  })

  // ── summary ────────────────────────────────────────────────────────────────

  // Added 29 Nov 2026 (TypeScript mutation sweep): a selected object that gains a key is a change,
  // even when every key it had keeps its value.
  await test('select emits when the selected object gains a key', () => {
    const s = store<{ o: Record<string, number> }>({ o: { a: 1 } })
    const st = s.select(x => x.o)
    let emissions = 0
    st.subscribe(() => emissions++)
    s.set({ o: { a: 1, b: 2 } })
    return emissions === 1
  })

  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription (store and select)', () => {
    const s = store({ n: 0 })
    let a = 0, b = 0
    const f = () => { a++ }
    const g = () => { b++ }
    const u = s.subscribe(f); s.subscribe(f); u(); u()
    const d = s.select(st => st.n)
    const v = d.subscribe(g); d.subscribe(g); v(); v()
    s.set({ n: 1 })
    return a === 1 && b === 1
  })

  // Added 29 Nov 2026: a subscriber that throws does not stop the others or the change, as in Go;
  // and one that unsubscribes itself does not make the next one skipped.
  await test('a subscriber that throws does not stop the others or the set', () => {
    const s = store({ n: 0 })
    let a = 0, b = 0
    s.subscribe(() => { throw new Error('subscriber fault') })
    s.subscribe(() => { a++ })
    const d = s.select(st => st.n)
    d.subscribe(() => { throw new Error('subscriber fault') })
    d.subscribe(() => { b++ })
    try { s.set({ n: 1 }) } catch { return false }
    return a === 1 && b === 1 && s.get().n === 1
  })

  await test('a subscriber that unsubscribes itself does not make the next one skipped', () => {
    const s = store({ n: 0 })
    let a = 0
    const u = s.subscribe(() => { u() })
    s.subscribe(() => { a++ })
    s.set({ n: 1 })
    return a === 1
  })

  // Until 25 Dec 2026 this ended the whole program with an unhandled rejection.
  await test('an async subscriber that rejects is like one that throws', async () => {
    const lost: unknown[] = []
    const hear = (e: unknown) => { lost.push(e) }
    process.on('unhandledRejection', hear)
    const s = store({ n: 0 })
    s.subscribe(async () => { throw new Error('the disk is full') })
    s.select(st => st.n).subscribe(async () => { throw new Error('the disk is full') })
    s.set({ n: 1 })
    await new Promise((r) => setTimeout(r, 5))
    process.off('unhandledRejection', hear)
    return s.get().n === 1 && lost.length === 0
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
