/**
 * genesis --- Level 7 test suite
 */

import { genesis, initialPrimitives, type Genesis, type GenesisConfig, type DomainAnalysis } from './genesis'

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) {
      console.log(`  \u2713 ${name}`)
      passed++
    } else {
      console.error(`  \u2717 ${name} --- returned false`)
      failed++
    }
  } catch (e) {
    console.error(`  \u2717 ${name} --- threw: ${e}`)
    failed++
  }
}

function defaultConfig(): GenesisConfig {
  return {
    knownPrimitives: ['identity', 'pipe', 'map', 'filter', 'reduce', 'store', 'cache', 'router', 'validator'],
    factoryTemplate: {
      languages: ['typescript'],
      levels: [0],
      primitives: { 0: ['identity'] },
    },
  }
}

async function run() {
  console.log('\ngenesis --- Level 7\n')

  // ---- Creation ----

  await test('creates a genesis instance', () => {
    const gen = genesis()
    return gen !== null && typeof gen.analyze === 'function'
  })

  await test('starts with no spawned factories', () => {
    const gen = genesis()
    return gen.spawned().length === 0 && gen.status().spawned === 0
  })

  // ---- Analyze ----

  await test('analyze decomposes domain spec into subsystems', () => {
    const gen = genesis(defaultConfig())
    const analysis = gen.analyze('Build a data store with caching. Add a router for API endpoints.')
    return analysis.subsystems.length >= 2 && analysis.domain.length > 0
  })

  await test('analyze maps known primitives', () => {
    const gen = genesis(defaultConfig())
    const analysis = gen.analyze('Use identity and pipe for data flow. Add a cache layer.')
    const allMapped = analysis.subsystems.flatMap(s => s.mappedPrimitives)
    return allMapped.includes('identity') && allMapped.includes('pipe')
  })

  await test('analyze identifies gaps for unknown domains', () => {
    const gen = genesis(defaultConfig())
    const analysis = gen.analyze('Build a quantum teleporter with warp drive')
    return analysis.gaps.length > 0
  })

  await test('analyze calculates coverage', () => {
    const gen = genesis(defaultConfig())
    const analysis = gen.analyze('Use identity and pipe. Build a quantum system.')
    return analysis.coverage >= 0 && analysis.coverage <= 1
  })

  await test('analyze emits domain:analyzed event', () => {
    let analyzed = false
    const gen = genesis(defaultConfig())
    gen.on('domain:analyzed', () => { analyzed = true })
    gen.analyze('Build something')
    return analyzed
  })

  await test('analyze emits primitive:mapped for known primitives', () => {
    const mapped: string[] = []
    const gen = genesis(defaultConfig())
    gen.on('primitive:mapped', (data) => { mapped.push(data.primitive) })
    gen.analyze('Build with identity and cache')
    return mapped.includes('identity') || mapped.includes('cache')
  })

  await test('analyze emits primitive:gap for missing primitives', () => {
    let gapFound = false
    const gen = genesis(defaultConfig())
    gen.on('primitive:gap', () => { gapFound = true })
    gen.analyze('Build a quantum teleporter')
    return gapFound
  })

  // ---- Spawn ----

  await test('spawn creates a new factory', async () => {
    const gen = genesis(defaultConfig())
    const spawned = await gen.spawn('Build a data processor')
    return spawned.factory !== null && spawned.domain.length > 0
  })

  await test('spawn adds to spawned list', async () => {
    const gen = genesis(defaultConfig())
    await gen.spawn('Build a validator system')
    return gen.spawned().length === 1
  })

  await test('spawn emits factory:spawning then factory:spawned', async () => {
    const events: string[] = []
    const gen = genesis(defaultConfig())
    gen.on('factory:spawning', () => events.push('spawning'))
    gen.on('factory:spawned', () => events.push('spawned'))
    await gen.spawn('Build a thing')
    return events.includes('spawning') && events.includes('spawned')
  })

  await test('spawn includes analysis in result', async () => {
    const gen = genesis(defaultConfig())
    const spawned = await gen.spawn('Use cache and store for state management')
    return spawned.analysis.subsystems.length > 0
  })

  await test('spawn accepts extra factory config', async () => {
    const gen = genesis(defaultConfig())
    const spawned = await gen.spawn('Build X', { maxRetries: 5 })
    return spawned.factory !== null
  })

  // ---- Status ----

  await test('status tracks spawned count', async () => {
    const gen = genesis(defaultConfig())
    await gen.spawn('Domain A')
    await gen.spawn('Domain B')
    return gen.status().spawned === 2
  })

  // ---- Unsubscribe ----

  await test('on() returns working unsubscribe', () => {
    const events: number[] = []
    const gen = genesis(defaultConfig())
    const unsub = gen.on('domain:analyzed', () => events.push(1))
    gen.analyze('A')
    unsub()
    gen.analyze('B')
    return events.length === 1
  })

  // ---- Found while writing the genesis's rules (29 Nov 2026) ----

  await test('a subsystem names its primitives once', () => {
    const g = genesis({ knownPrimitives: ['cache', 'store'] })
    return g.analyze('Cache then store then cache again').subsystems[0].mappedPrimitives.join() === 'cache,store'
  })

  await test('a gap primitive comes once', async () => {
    const g = genesis({ knownPrimitives: ['cache'] })
    const sf = await g.spawn('The ledger of accounts. The ledger again')
    return initialPrimitives(sf.analysis).join() === 'ledger' && (sf.factory as any) !== undefined
  })

  await test('a spec with no subsystem is refused', async () => {
    const g = genesis()
    try { await g.spawn('... . ..'); return false } catch { return g.status().spawned === 0 }
  })

  // ---- Summary ----
  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription', async () => {
    let n = 0
    const f = () => { n++ }
    const gen = genesis(defaultConfig())
    const u = gen.on('domain:analyzed', f); gen.on('domain:analyzed', f); u(); u()
    gen.analyze('Build something')
    return n === 1
  })

  // Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
  await test('a listener that throws does not stop the others or the call', async () => {
    let n = 0
    const f = () => { n++ }
    const bad = () => { throw new Error('listener fault') }
    const gen = genesis(defaultConfig())
    gen.on('domain:analyzed', bad); gen.on('domain:analyzed', f)
    gen.analyze('Build something')
    return n === 1
  })

  // Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
  // does not make the next one skipped.
  await test('a listener that unsubscribes itself does not make the next one skipped', async () => {
    let n = 0
    const f = () => { n++ }
    let u = () => {}
    const self = () => { u() }
    const gen = genesis(defaultConfig())
    u = gen.on('domain:analyzed', self); gen.on('domain:analyzed', f)
    gen.analyze('Build something')
    return n === 1
  })

  // 6 Dec 2026: a sentence of three characters or fewer was dropped, so 'CRM', 'API' and
  // 'CRM.\nETL.' were refused as having no subsystem, and '----' counted as one.
  await test('a short sentence is a subsystem and a sentence with no word is not', async () => {
    let ok = true
    for (const [spec, n] of [['CRM', 1], ['API', 1], ['CRM.\nETL.', 2], ['a b', 1], ['x', 1], ['7', 1], ['\u00e9t\u00e9', 1], ['DB. A ledger of accounts', 2]] as [string, number][]) {
      const gen = genesis()
      const spawned = await gen.spawn(spec)
      ok = ok && gen.analyze(spec).subsystems.length === n && spawned.analysis.subsystems.length === n
    }
    for (const spec of ['...', '----', '-- . ?? . (!)', '. \n ,,,,']) {
      const gen = genesis()
      let refused = false
      try { await gen.spawn(spec) } catch (e) { refused = /no subsystem/i.test((e as Error).message) }
      ok = ok && refused && gen.analyze(spec).subsystems.length === 0
    }
    const mixed = genesis().analyze('----. CRM. !!!!. ok').subsystems.map((s) => s.description).join()
    const known = genesis({ knownPrimitives: ['db'] }).analyze('DB').subsystems[0].mappedPrimitives.join()
    return ok && mixed === 'CRM,ok' && known === 'db'
  })

  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => {
  console.error(e)
  process.exit(1)
})
