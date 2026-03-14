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
    const d = delay(500)
    d.cancel()
    await d
    const elapsed = Date.now() - start
    return elapsed < 100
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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`scheduler: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
