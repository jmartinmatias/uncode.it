import { pool, acquire, release, PoolError, PoolTimeoutError } from './index'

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
  // S1: acquire returns a resource
  await test('S1: acquire returns resource', async () => {
    let id = 0
    const p = pool(() => ({ id: ++id }), { size: 2 })
    const r = await p.acquire()
    p.release(r)
    await p.close()
    return r.id === 1
  })

  // S2: acquire creates new resources up to max size
  await test('S2: creates up to max size', async () => {
    let created = 0
    const p = pool(() => { created++; return created }, { size: 3 })
    const r1 = await p.acquire()
    const r2 = await p.acquire()
    const r3 = await p.acquire()
    p.release(r1); p.release(r2); p.release(r3)
    await p.close()
    return created === 3
  })

  // S3: released resource is reused
  await test('S3: released resource reused', async () => {
    let created = 0
    const p = pool(() => ++created, { size: 1 })
    const r1 = await p.acquire()
    p.release(r1)
    const r2 = await p.acquire()
    p.release(r2)
    await p.close()
    return created === 1 && r1 === r2
  })

  // S4: stats reports correctly
  await test('S4: stats reports correctly', async () => {
    const p = pool(() => ({}), { size: 5 })
    const r1 = await p.acquire()
    const r2 = await p.acquire()
    const stats = p.stats()
    p.release(r1); p.release(r2)
    await p.close()
    return stats.size === 5 && stats.inUse === 2 && stats.available === 0
  })

  // S5: stats after release
  await test('S5: stats after release', async () => {
    const p = pool(() => ({}), { size: 3 })
    const r1 = await p.acquire()
    p.release(r1)
    const stats = p.stats()
    await p.close()
    return stats.inUse === 0 && stats.available === 1
  })

  // S6: timeout when pool exhausted
  await test('S6: timeout when exhausted', async () => {
    const p = pool(() => 'r', { size: 1, timeout: 50 })
    const r = await p.acquire()
    try {
      await p.acquire()
      p.release(r)
      await p.close()
      return false
    } catch (e) {
      p.release(r)
      await p.close()
      return e instanceof PoolTimeoutError
    }
  })

  // S7: waiter gets resource when released
  await test('S7: waiter gets resource on release', async () => {
    const p = pool(() => 'resource', { size: 1, timeout: 1000 })
    const r1 = await p.acquire()
    const waitPromise = p.acquire()
    // Release after a short delay
    setTimeout(() => p.release(r1), 20)
    const r2 = await waitPromise
    p.release(r2)
    await p.close()
    return r2 === 'resource'
  })

  // S8: release unknown resource throws
  await test('S8: release unknown resource throws', async () => {
    const p = pool(() => 'r', { size: 2 })
    try {
      p.release('unknown' as any)
      await p.close()
      return false
    } catch (e) {
      await p.close()
      return e instanceof PoolError && (e as PoolError).message === 'Resource not found in pool'
    }
  })

  // S9: close rejects waiting acquires
  await test('S9: close rejects waiters', async () => {
    const p = pool(() => 'r', { size: 1, timeout: 5000 })
    const r = await p.acquire()
    const waitPromise = p.acquire()
    await p.close()
    try {
      await waitPromise
      return false
    } catch (e) {
      return e instanceof PoolError && (e as PoolError).message === 'Pool is closed'
    }
  })

  // S10: acquire after close throws
  await test('S10: acquire after close throws', async () => {
    const p = pool(() => 'r', { size: 2 })
    await p.close()
    try {
      await p.acquire()
      return false
    } catch (e) {
      return e instanceof PoolError && (e as PoolError).message === 'Pool is closed'
    }
  })

  // S11: health check discards unhealthy resources
  await test('S11: health check discards unhealthy', async () => {
    let created = 0
    const p = pool(() => ({ id: ++created, healthy: created !== 1 }), {
      size: 2,
      healthCheck: (r) => r.healthy,
    })
    const r1 = await p.acquire()
    // r1 has id=1, healthy=false
    p.release(r1)
    // Acquiring again should discard r1 (unhealthy) and create new
    const r2 = await p.acquire()
    p.release(r2)
    await p.close()
    return r2.id === 2 && created === 2
  })

  // S12: onDestroy called when resource destroyed
  await test('S12: onDestroy called', async () => {
    const destroyed: string[] = []
    const p = pool(() => 'res', {
      size: 2,
      onDestroy: (r) => { destroyed.push(r) },
    })
    const r1 = await p.acquire()
    p.release(r1)
    await p.close()
    return destroyed.length === 1 && destroyed[0] === 'res'
  })

  // S13: functional acquire/release
  await test('S13: functional acquire/release', async () => {
    const p = pool(() => 42, { size: 1 })
    const r = await acquire(p)
    release(p, r)
    await p.close()
    return r === 42
  })

  // S14: pool with async create function
  await test('S14: async create function', async () => {
    const p = pool(async () => {
      await new Promise(r => setTimeout(r, 10))
      return 'async-resource'
    }, { size: 2 })
    const r = await p.acquire()
    p.release(r)
    await p.close()
    return r === 'async-resource'
  })

  // S15: default pool size is 10
  await test('S15: default pool size is 10', async () => {
    const p = pool(() => 'r')
    const stats = p.stats()
    await p.close()
    return stats.size === 10
  })

  // S16: PoolError and PoolTimeoutError are proper errors
  await test('S16: error classes', () => {
    const pe = new PoolError('test')
    const pte = new PoolTimeoutError()
    return pe.name === 'PoolError' && pe.message === 'test'
      && pte.name === 'PoolTimeoutError' && pte instanceof PoolError
  })

  // Rules proved in Lean (pool section of proofs/lean/Uncode/Level2.lean), about a model.
  // This code is tested against them.
  const pause = (ms: number) => new Promise<void>(r => setTimeout(r, ms))
  const counted = (size: number, timeout = 200) => {
    const log = { made: 0 }
    const p = pool(async () => { await pause(3); return { id: ++log.made } }, { size, timeout })
    return { p, log }
  }

  await test('rule: never more resources than the size, however many ask at once', async () => {
    for (const size of [1, 2, 3]) {
      const { p, log } = counted(size, 60)
      const settled = await Promise.allSettled([1, 2, 3, 4, 5, 6].map(() => p.acquire()))
      const granted = settled.filter(r => r.status === 'fulfilled').length
      if (log.made !== size || granted !== size || p.stats().inUse !== size) return false
    }
    return true
  })

  await test('rule: an idle resource is reused, and none is made', async () => {
    const { p, log } = counted(3)
    const a = await p.acquire()
    p.release(a)
    const b = await p.acquire()
    return a === b && log.made === 1
  })

  await test('rule: a full pool makes nothing more; the asker waits and is served by the next release', async () => {
    const { p, log } = counted(1)
    const a = await p.acquire()
    let served: unknown = null
    const waiting = p.acquire().then(r => { served = r })
    await pause(15)
    const stillWaiting = served === null && log.made === 1
    p.release(a)
    await waiting
    return stillWaiting && served === a && p.stats().available === 0 && p.stats().inUse === 1
  })

  await test('rule: a resource given back goes to the first in line', async () => {
    const { p } = counted(1)
    const a = await p.acquire()
    const order: string[] = []
    const first = p.acquire().then(r => { order.push('first'); return r })
    const second = p.acquire().then(r => { order.push('second'); return r })
    await pause(10)
    p.release(a)
    const r1 = await first
    p.release(r1)
    await second
    return order.join() === 'first,second'
  })

  await test('rule: with nobody waiting, a resource given back lies idle', async () => {
    const { p } = counted(2)
    const a = await p.acquire()
    p.release(a)
    return p.stats().available === 1 && p.stats().inUse === 0
  })

  await test('rule: giving back what is not out is refused, so extra releases cannot grow the pool', async () => {
    const { p, log } = counted(1)
    const a = await p.acquire()
    p.release(a)
    let refused = 0
    try { p.release(a) } catch { refused++ }
    try { p.release({ id: 99 }) } catch { refused++ }
    const b = await p.acquire()
    return refused === 2 && b === a && log.made === 1 && p.stats().available === 0
  })

  await test('rule: whoever gives up waiting leaves the line, and the next in line is still served', async () => {
    const { p } = counted(1, 30)
    const a = await p.acquire()
    const impatient = p.acquire().then(() => 'served', () => 'gave up')
    await pause(50)
    const patient = pool(async () => 0, { size: 1 }) // unrelated pool: instances do not share a line
    void patient
    const next = p.acquire()
    p.release(a)
    return (await impatient) === 'gave up' && (await next) === a
  })

  // Rule proved in Lean (pool_closed_and_all_back_destroys_everything, pool_closed_refuses)
  await test('rule: after close and all back, everything made was destroyed once', async () => {
    const made: object[] = []; const destroyed: object[] = []
    const p = pool(() => { const r = {}; made.push(r); return r }, { size: 3, onDestroy: (r) => { destroyed.push(r) } })
    const a = await p.acquire(); const b = await p.acquire(); const c = await p.acquire()
    p.release(a)
    await p.close()
    const idleDestroyed = destroyed.length === 1 && destroyed[0] === a
    let refused = false
    try { await p.acquire() } catch (e) { refused = e instanceof PoolError }
    p.release(b); p.release(c)
    await pause(5)
    return idleDestroyed && refused && made.length === 3 && destroyed.length === 3 && made.every((r) => destroyed.filter((d) => d === r).length === 1) && p.stats().available === 0
  })

  // Before 25 Dec 2026 the first that failed ended the closing, and the others were never destroyed.
  await test('rule: close destroys every idle resource, though one fails to go', async () => {
    const destroyed: object[] = []
    const p = pool(() => ({}), { size: 3, onDestroy: (r) => { destroyed.push(r); if (destroyed.length === 1) throw new Error('bad') } })
    const held = await Promise.all([p.acquire(), p.acquire(), p.acquire()])
    held.forEach((r) => p.release(r))
    let said = ''
    try { await p.close() } catch (e) { said = (e as Error).message }
    return said === 'bad' && destroyed.length === 3 && p.stats().available === 0
  })

  await test('a waiting limit longer than one timer can hold is kept, and Infinity is no limit', async () => {
    for (const timeout of [2147483648, Infinity]) {
      const p = pool(() => ({}), { size: 1, timeout })
      const a = await p.acquire()
      setTimeout(() => p.release(a), 20)
      if (await p.acquire() !== a) return false
    }
    return !process.getActiveResourcesInfo().includes('Timeout')
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`pool: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
