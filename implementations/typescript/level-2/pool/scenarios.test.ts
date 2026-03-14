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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`pool: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
