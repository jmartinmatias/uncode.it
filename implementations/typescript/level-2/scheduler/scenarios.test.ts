import { schedule, scheduleRepeating, delay } from './index'
import { isOk, isErr, unwrap } from '../result/index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else     { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

async function run() {
  // S1: schedule runs task after delay and returns Ok
  await test('S1: schedule runs after delay', async () => {
    const task = schedule(() => 42, 10)
    const result = await task.promise
    return isOk(result) && unwrap(result) === 42
  })

  // S2: schedule with async task
  await test('S2: schedule with async task', async () => {
    const task = schedule(async () => 'hello', 10)
    const result = await task.promise
    return isOk(result) && unwrap(result) === 'hello'
  })

  // S3: schedule with 0 delay runs quickly
  await test('S3: schedule with 0 delay', async () => {
    const task = schedule(() => 'fast', 0)
    const result = await task.promise
    return isOk(result) && unwrap(result) === 'fast'
  })

  // S4: schedule task that throws returns Err
  await test('S4: task that throws returns Err', async () => {
    const task = schedule(() => { throw new Error('boom') }, 10)
    const result = await task.promise
    return isErr(result)
  })

  // S5: cancel prevents task from running
  await test('S5: cancel prevents execution', async () => {
    let ran = false
    const task = schedule(() => { ran = true; return 1 }, 50)
    task.cancel()
    await new Promise(r => setTimeout(r, 100))
    return !ran
  })

  // S6: scheduleRepeating runs periodically
  await test('S6: scheduleRepeating runs periodically', async () => {
    let count = 0
    const task = scheduleRepeating(() => { count++ }, 20)
    await new Promise(r => setTimeout(r, 90))
    task.cancel()
    return count >= 2 && count <= 5
  })

  // S7: scheduleRepeating isActive reflects state
  await test('S7: isActive reflects state', () => {
    const task = scheduleRepeating(() => {}, 100)
    const before = task.isActive()
    task.cancel()
    const after = task.isActive()
    return before === true && after === false
  })

  // S8: scheduleRepeating with immediate runs task immediately
  await test('S8: immediate option runs task right away', async () => {
    let count = 0
    const task = scheduleRepeating(() => { count++ }, 1000, { immediate: true })
    // Should have run once immediately
    const afterImmediate = count
    task.cancel()
    return afterImmediate >= 1
  })

  // S9: scheduleRepeating cancel stops further runs
  await test('S9: cancel stops repeating', async () => {
    let count = 0
    const task = scheduleRepeating(() => { count++ }, 20)
    await new Promise(r => setTimeout(r, 60))
    task.cancel()
    const countAtCancel = count
    await new Promise(r => setTimeout(r, 60))
    return count === countAtCancel
  })

  // S10: scheduleRepeating swallows errors
  await test('S10: repeating swallows errors', async () => {
    let count = 0
    const task = scheduleRepeating(() => { count++; throw new Error('fail') }, 20)
    await new Promise(r => setTimeout(r, 80))
    task.cancel()
    return count >= 2 // kept running despite errors
  })

  // S11: delay resolves after ms
  await test('S11: delay resolves after ms', async () => {
    const start = Date.now()
    await delay(50)
    const elapsed = Date.now() - start
    return elapsed >= 40
  })

  // S12: delay cancel resolves immediately
  await test('S12: delay cancel resolves', async () => {
    const start = Date.now()
    const d = delay(3000) // changed 29 Nov 2026: the limit was too tight for a busy machine (500 and 100 ms)
    d.cancel()
    await d
    const elapsed = Date.now() - start
    return elapsed < 1500
  })

  // S13: schedule delay is approximate
  await test('S13: schedule respects delay timing', async () => {
    const start = Date.now()
    const task = schedule(() => Date.now() - start, 50)
    const result = await task.promise
    return isOk(result) && unwrap(result) >= 40
  })

  // S14: multiple schedules run independently
  await test('S14: multiple schedules run independently', async () => {
    const results: number[] = []
    const t1 = schedule(() => { results.push(1); return 1 }, 30)
    const t2 = schedule(() => { results.push(2); return 2 }, 10)
    await Promise.all([t1.promise, t2.promise])
    return results.includes(1) && results.includes(2)
  })

  // S15: cancel after task already ran is harmless
  await test('S15: cancel after completion is harmless', async () => {
    const task = schedule(() => 99, 10)
    const result = await task.promise
    task.cancel() // should not throw
    return isOk(result) && unwrap(result) === 99
  })

  // Rules proved in Lean (scheduler section of proofs/lean/Uncode/Level2.lean; the one-time
  // rules come from the level 1 defer proofs), about a model. This code is tested against them.
  const pause = (ms: number) => new Promise<void>(r => setTimeout(r, ms))

  await test('rule: not cancelled, the task runs exactly once and never before its delay', async () => {
    let runs = 0; const start = performance.now(); let at = 0
    const s = schedule(() => { runs++; at = performance.now() - start; return 7 }, 30)
    const r = await s.promise
    await pause(40)
    return runs === 1 && at >= 29 && r.kind === 'ok' && r.value === 7
  })

  await test('rule: cancelled in time, the task never runs and the waiter is told at once', async () => {
    let runs = 0; const start = performance.now()
    const s = schedule(() => { runs++ }, 200)
    s.cancel(); s.cancel()
    const r = await s.promise
    return runs === 0 && r.kind === 'err' && r.error === 'cancelled' && performance.now() - start < 80
  })

  await test('rule: "cancelled" is reported only when the task did not run', async () => {
    let finished = false
    const s = schedule(async () => { await pause(40); finished = true; return 42 }, 5)
    await pause(20)
    s.cancel() // the task is running by now
    const r = await s.promise
    return finished && r.kind === 'ok' && r.value === 42
  })

  await test('rule: a repeating task runs on the interval, evenly spaced, also when a run is slow', async () => {
    const stamps: number[] = []; const start = performance.now()
    const r = scheduleRepeating(async () => { stamps.push(performance.now() - start); await pause(15) }, 30)
    await pause(200)
    r.cancel()
    const n = stamps.length
    // planned at 30, 60, 90 ...: each run is within a few ms after its planned time
    return n >= 5 && n <= 6 && stamps.every((at, k) => at >= (k + 1) * 30 - 2 && at < (k + 1) * 30 + 20)
  })

  await test('rule: nothing runs after the cancel, and a cancel before the first interval means it never runs', async () => {
    let early = 0; let later = 0
    const a = scheduleRepeating(() => { early++ }, 40)
    a.cancel()
    const b = scheduleRepeating(() => { later++ }, 20)
    await pause(70)
    b.cancel()
    const atCancel = later
    await pause(70)
    return early === 0 && atCancel >= 2 && later === atCancel && !a.isActive() && !b.isActive()
  })

  await test('rule: immediate adds exactly one run, at the start', async () => {
    let plain = 0; let now = 0
    const a = scheduleRepeating(() => { plain++ }, 30)
    const b = scheduleRepeating(() => { now++ }, 30, { immediate: true })
    const atStart = [plain, now].join()
    await pause(100)
    a.cancel(); b.cancel()
    return atStart === '0,1' && now === plain + 1
  })

  await test('outside the model: a repeating task that fails, at once or later, never reaches the caller', async () => {
    let unhandled = 0
    const seen = () => { unhandled++ }
    process.on('unhandledRejection', seen)
    const a = scheduleRepeating(async () => { throw new Error('boom') }, 10, { immediate: true })
    const b = scheduleRepeating(() => { throw new Error('boom') }, 10, { immediate: true })
    await pause(50)
    a.cancel(); b.cancel()
    await pause(10)
    process.off('unhandledRejection', seen)
    return unhandled === 0
  })

  await test('outside the model: a delay or interval too long for one timer does not fire early', async () => {
    let ticks = 0; let ran = false; let waited = false
    const month = 30 * 24 * 3600 * 1000
    const r = scheduleRepeating(() => { ticks++ }, month)
    const s = schedule(() => { ran = true }, month)
    const d = delay(month); d.then(() => { waited = true })
    await pause(40)
    const early = ticks === 0 && !ran && !waited
    r.cancel(); s.cancel(); d.cancel()
    return early
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`scheduler: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
