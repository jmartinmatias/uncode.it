/**
 * cache tests — Level 3
 */

import { createCache, Cache, some, nothing } from './cache'

// ─── Test harness ─────────────────────────────────────────────────────────────

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      passed++
      console.log(`✅ ${name}`)
    } else {
      failed++
      console.log(`❌ ${name}`)
    }
  } catch (e) {
    failed++
    console.log(`❌ ${name} — threw: ${e}`)
  }
}

function sleep(ms: number) {
  return new Promise<void>(resolve => setTimeout(resolve, ms))
}

// ─── Tests ────────────────────────────────────────────────────────────────────

async function run() {
  // S1: Basic set and get — hit
  await test('S1: set/get returns some(value) on hit', () => {
    const cache = createCache<string, number>()
    cache.set('x', 42)
    const result = cache.get('x')
    return result.kind === 'some' && result.kind === 'some' && result.value === 42
  })

  // S2: get on missing key returns nothing
  await test('S2: get on missing key returns nothing', () => {
    const cache = createCache<string, number>()
    const result = cache.get('missing')
    return result.kind === 'none'
  })

  // S3: has() returns true for present, false for absent
  await test('S3: has() reflects cache presence', () => {
    const cache = createCache<string, string>()
    cache.set('a', 'hello')
    return cache.has('a') === true && cache.has('b') === false
  })

  // S4: delete() removes entry
  await test('S4: delete() removes the entry', () => {
    const cache = createCache<string, number>()
    cache.set('k', 1)
    const deleted = cache.delete('k')
    return deleted === true && cache.get('k').kind === 'none'
  })

  // S5: clear() empties cache
  await test('S5: clear() empties the cache', () => {
    const cache = createCache<string, number>()
    cache.set('a', 1)
    cache.set('b', 2)
    cache.clear()
    return cache.size() === 0
  })

  // S6: size() returns correct count
  await test('S6: size() returns the number of entries', () => {
    const cache = createCache<string, number>()
    cache.set('a', 1)
    cache.set('b', 2)
    cache.set('c', 3)
    return cache.size() === 3
  })

  // S7: keys() returns all keys
  await test('S7: keys() returns all current keys', () => {
    const cache = createCache<string, number>()
    cache.set('x', 10)
    cache.set('y', 20)
    const keys = cache.keys().sort()
    return keys.length === 2 && keys[0] === 'x' && keys[1] === 'y'
  })

  // S8: entries() returns [key, value] pairs
  await test('S8: entries() returns all key-value pairs', () => {
    const cache = createCache<string, number>()
    cache.set('a', 1)
    cache.set('b', 2)
    const entries = cache.entries().sort(([ka], [kb]) => ka.localeCompare(kb))
    return entries.length === 2 &&
      entries[0][0] === 'a' && entries[0][1] === 1 &&
      entries[1][0] === 'b' && entries[1][1] === 2
  })

  // S9: TTL expiry — get returns nothing after TTL
  await test('S9: TTL expiry — get returns nothing after TTL elapses', async () => {
    const cache = createCache<string, string>({ ttlMs: 50 })
    cache.set('temp', 'value')
    await sleep(80)
    const result = cache.get('temp')
    return result.kind === 'none'
  })

  // S10: TTL expiry — per-entry TTL override
  await test('S10: per-entry TTL override overrides default TTL', async () => {
    const cache = createCache<string, string>({ ttlMs: 5000 })
    cache.set('short', 'value', 50)  // override with 50ms
    await sleep(80)
    return cache.get('short').kind === 'none'
  })

  // S11: LRU eviction — oldest evicted when maxSize reached
  await test('S11: LRU eviction removes least-recently-used entry at capacity', () => {
    const cache = createCache<string, number>({ maxSize: 3 })
    cache.set('a', 1)
    cache.set('b', 2)
    cache.set('c', 3)
    // Access 'a' and 'b' to make 'c' the LRU
    cache.get('a')
    cache.get('b')
    // Adding 'd' should evict 'c' (LRU)
    cache.set('d', 4)
    return cache.has('c') === false && cache.has('a') && cache.has('b') && cache.has('d')
  })

  // S12: LRU — recently used entry is not evicted
  await test('S12: LRU keeps recently used entries alive', () => {
    const cache = createCache<string, number>({ maxSize: 2 })
    cache.set('a', 1)
    cache.set('b', 2)
    cache.get('a')  // 'a' is now MRU, 'b' is LRU
    cache.set('c', 3)  // should evict 'b'
    return cache.has('a') === true && cache.has('b') === false && cache.has('c') === true
  })

  // S13: wrap() caches function results
  await test('S13: wrap() caches the result of an async function', async () => {
    let calls = 0
    const cache = createCache<string, string>()
    const wrapped = cache.wrap(async (id: string) => {
      calls++
      return `user-${id}`
    })
    const r1 = await wrapped('42')
    const r2 = await wrapped('42')
    return r1 === 'user-42' && r2 === 'user-42' && calls === 1
  })

  // S14: wrap() uses custom keyFn
  await test('S14: wrap() uses custom keyFn to derive cache key', async () => {
    let calls = 0
    const cache = createCache<string, number>()
    const wrapped = cache.wrap(
      async (a: number, b: number) => { calls++; return a + b },
      (a, b) => `${a}+${b}`,
    )
    await wrapped(1, 2)
    await wrapped(1, 2)
    return calls === 1
  })

  // Until 25 Dec 2026 the default key was the first argument as text: every plain object reads
  // "[object Object]", so the second caller was given the first caller's data.
  await test('wrap(): two objects, or 1 and "1", are not one key', async () => {
    const byObject = createCache<unknown, string>().wrap(async (q: { id: number }) => `user-${q.id}`)
    const byType = createCache<unknown, string>().wrap(async (x: unknown) => typeof x)
    return (await byObject({ id: 1 })) === 'user-1' && (await byObject({ id: 2 })) === 'user-2'
      && (await byType(1)) === 'number' && (await byType('1')) === 'string'
  })

  await test('wrap(): an object is not cached without a keyFn, and is with one', async () => {
    let calls = 0
    const cache = createCache<unknown, string>()
    const f = cache.wrap(async (q: { id: number }) => `${++calls}: user-${q.id}`)
    const q = { id: 1 }
    const first = await f(q)
    q.id = 2 // the same object, now another question
    const second = await f(q)
    const g = createCache<unknown, number>().wrap(async (_q: { id: number }) => ++calls, (q) => q.id)
    return first === '1: user-1' && second === '2: user-2' && cache.size() === 0
      && (await g({ id: 1 })) === 3 && (await g({ id: 1 })) === 3
  })

  // Until 25 Dec 2026 this ended the whole program with an unhandled rejection.
  await test('an async onEvict that rejects is like one that throws', async () => {
    const lost: unknown[] = []
    const hear = (e: unknown) => { lost.push(e) }
    process.on('unhandledRejection', hear)
    const c = createCache<string, number>({ maxSize: 1, onEvict: async () => { throw new Error('the disk is full') } })
    c.set('a', 1); c.set('b', 2)
    await new Promise((r) => setTimeout(r, 5))
    process.off('unhandledRejection', hear)
    return c.size() === 1 && lost.length === 0
  })

  // S15: on('hit') fires on cache hit
  await test('S15: on("hit") event fires on cache hit', () => {
    const hits: string[] = []
    const cache = createCache<string, number>()
    cache.on('hit', ({ key }) => hits.push(key as string))
    cache.set('k', 1)
    cache.get('k')
    return hits.length === 1 && hits[0] === 'k'
  })

  // S16: on('miss') fires on cache miss
  await test('S16: on("miss") event fires on cache miss', () => {
    const misses: string[] = []
    const cache = createCache<string, number>()
    cache.on('miss', ({ key }) => misses.push(key as string))
    cache.get('absent')
    return misses.length === 1 && misses[0] === 'absent'
  })

  // S17: on('set') fires when entry is set
  await test('S17: on("set") event fires when a value is stored', () => {
    const sets: Array<{ key: string; value: number }> = []
    const cache = createCache<string, number>()
    cache.on('set', ({ key, value }) => sets.push({ key: key as string, value: value! }))
    cache.set('z', 99)
    return sets.length === 1 && sets[0].key === 'z' && sets[0].value === 99
  })

  // S18: on('evict') fires when LRU entry is evicted
  await test('S18: on("evict") event fires on LRU eviction', () => {
    const evicted: string[] = []
    const cache = createCache<string, number>({ maxSize: 2 })
    cache.on('evict', ({ key }) => evicted.push(key as string))
    cache.set('a', 1)
    cache.set('b', 2)
    cache.set('c', 3)  // evicts 'a'
    return evicted.length === 1 && evicted[0] === 'a'
  })

  // S19: on('expire') fires when TTL-expired entry is lazily evicted
  await test('S19: on("expire") event fires on lazy TTL expiry', async () => {
    const expired: string[] = []
    const cache = createCache<string, number>({ ttlMs: 50 })
    cache.on('expire', ({ key }) => expired.push(key as string))
    cache.set('temp', 1)
    await sleep(80)
    cache.get('temp')  // triggers lazy expiry
    return expired.length === 1 && expired[0] === 'temp'
  })

  // S20: set() overwrites existing entry
  await test('S20: set() overwrites existing entry', () => {
    const cache = createCache<string, number>()
    cache.set('k', 1)
    cache.set('k', 99)
    const r = cache.get('k')
    return r.kind === 'some' && r.kind === 'some' && r.value === 99
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  // Added 29 Nov 2026: the spec's options defaultTTL and onEvict were not read.
  await test('spec options: defaultTTL expires entries, onEvict hears evictions', async () => {
    const evicted: unknown[] = []
    const c = new Cache<string, number>({ maxSize: 1, defaultTTL: 20, onEvict: (k) => { evicted.push(k) } })
    c.set('a', 1)
    c.set('b', 2)
    await new Promise((r) => setTimeout(r, 60))
    return evicted.length === 1 && evicted[0] === 'a' && c.get('b').kind === 'none'
  })

  console.log(`cache: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
