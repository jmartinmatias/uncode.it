/**
 * federation --- Level 7 test suite
 */

import { federation, type Federation, type FederationConfig, type RouteRequest } from './federation'
import { factory, type Factory, type FactoryConfig } from '../../level-6/factory/factory'
import { agent } from '../../level-5/agent/agent'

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

function makeFactory(lang: string = 'typescript'): Factory {
  return factory({
    languages: [lang],
    levels: [0, 1],
    primitives: { 0: ['identity'], 1: ['pipe'] },
    builderAgent: (_l, _lv, prim) => agent({
      name: `builder-${prim}`,
      tools: [{
        name: 'generate',
        description: 'generate',
        execute: () => `export function ${prim}(x) { return x }`,
      }],
      planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
    }),
    evaluatorAgent: (_l, _lv, prim) => agent({
      name: `eval-${prim}`,
      tools: [{
        name: 'evaluate',
        description: 'evaluate',
        execute: () => ({ score: 0.95, feedback: 'Good' }),
      }],
      planner: { plan: () => [{ name: 's1', tool: 'evaluate', input: {} }] },
    }),
  })
}

async function run() {
  console.log('\nfederation --- Level 7\n')

  // ---- Creation ----

  await test('creates a federation', () => {
    const fed = federation()
    return fed !== null && typeof fed.route === 'function'
  })

  await test('starts with empty pool', () => {
    const fed = federation()
    const s = fed.status()
    return s.factories === 0 && s.totalBuilds === 0
  })

  // ---- Factory management ----

  await test('addFactory registers a factory', () => {
    const fed = federation()
    fed.addFactory('ts-main', makeFactory(), { languages: ['typescript'], levels: [0, 1] })
    return fed.factories().length === 1 && fed.status().factories === 1
  })

  await test('addFactory emits factory:added event', () => {
    let added = false
    const fed = federation()
    fed.on('factory:added', () => { added = true })
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    return added
  })

  await test('removeFactory removes and returns true', () => {
    const fed = federation()
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    const removed = fed.removeFactory('ts')
    return removed && fed.status().factories === 0
  })

  await test('removeFactory returns false for unknown', () => {
    const fed = federation()
    return !fed.removeFactory('nonexistent')
  })

  // ---- Routing ----

  await test('route() sends request to matching factory', async () => {
    const fed = federation()
    fed.addFactory('ts', makeFactory('typescript'), { languages: ['typescript'], levels: [0, 1] })
    const result = await fed.route({ lang: 'typescript', level: 0, primitive: 'identity' })
    return result.ok === true
  })

  await test('route() fails when no factory matches', async () => {
    const fed = federation()
    fed.addFactory('ts', makeFactory('typescript'), { languages: ['typescript'], levels: [0] })
    const result = await fed.route({ lang: 'rust', level: 0, primitive: 'identity' })
    return result.ok === false && result.error !== undefined
  })

  await test('route() emits request:routed event', async () => {
    let routed = false
    const fed = federation()
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    fed.on('request:routed', () => { routed = true })
    await fed.route({ lang: 'typescript', level: 0, primitive: 'identity' })
    return routed
  })

  await test('route() prefers domain-matching factory', async () => {
    let routedTo = ''
    const fed = federation({ routingStrategy: 'domain' })
    fed.addFactory('general', makeFactory(), { languages: ['typescript'], levels: [0] })
    fed.addFactory('finance', makeFactory(), { languages: ['typescript'], levels: [0], domain: 'finance' })
    fed.on('request:routed', (data) => { routedTo = data.factory })
    await fed.route({ lang: 'typescript', level: 0, primitive: 'identity', domain: 'finance' })
    return routedTo === 'finance'
  })

  // ---- Status ----

  await test('status reflects build counts', async () => {
    const fed = federation()
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    await fed.route({ lang: 'typescript', level: 0, primitive: 'identity' })
    const s = fed.status()
    return s.totalBuilds === 1 && s.healthy === 1
  })

  // ---- Broadcast ----

  await test('broadcast reaches all factories', async () => {
    const fed = federation()
    fed.addFactory('a', makeFactory(), { languages: ['typescript'], levels: [0] })
    fed.addFactory('b', makeFactory(), { languages: ['typescript'], levels: [0] })
    const results = await fed.broadcast({ type: 'health-check', payload: {} })
    return results.length === 2 && results.every(r => r.applied)
  })

  await test('broadcast emits broadcast:sent event', async () => {
    let sent = false
    const fed = federation()
    fed.addFactory('a', makeFactory(), { languages: ['typescript'], levels: [0] })
    fed.on('broadcast:sent', () => { sent = true })
    await fed.broadcast({ type: 'health-check', payload: {} })
    return sent
  })

  // ---- Unsubscribe ----

  await test('on() returns working unsubscribe', () => {
    const events: number[] = []
    const fed = federation()
    const unsub = fed.on('factory:added', () => events.push(1))
    fed.addFactory('a', makeFactory(), { languages: ['typescript'], levels: [0] })
    unsub()
    fed.addFactory('b', makeFactory(), { languages: ['typescript'], levels: [0] })
    return events.length === 1
  })

  // ---- Found while writing the federation's rules (29 Nov 2026) ----

  await test('under load a busy degraded factory is still chosen when it is the only one', async () => {
    const sick: any = { ...makeFactory(), status: () => { throw new Error('down') } }
    const fed = federation({ routingStrategy: 'load' })
    fed.addFactory('only', sick, { languages: ['typescript'], levels: [0] })
    await fed.broadcast({ type: 'health-check', payload: {} })
    const degraded = fed.status().degraded === 1
    for (let k = 0; k < 3; k++) await fed.route({ lang: 'typescript', level: 5, primitive: 'identity' })
    return degraded && fed.status().totalBuilds === 3
  })

  await test('the pool keeps its own capabilities', async () => {
    const fed = federation()
    const caps = { languages: ['typescript'], levels: [0] }
    fed.addFactory('a', makeFactory(), caps)
    caps.languages.length = 0
    await fed.route({ lang: 'typescript', level: 0, primitive: 'identity' })
    return fed.status().totalBuilds === 1
  })

  // ---- Summary ----
  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription', async () => {
    let n = 0
    const f = () => { n++ }
    const fed = federation()
    const u = fed.on('factory:added', f); fed.on('factory:added', f); u(); u()
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    return n === 1
  })

  // Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
  await test('a listener that throws does not stop the others or the call', async () => {
    let n = 0
    const f = () => { n++ }
    const bad = () => { throw new Error('listener fault') }
    const fed = federation()
    fed.on('factory:added', bad); fed.on('factory:added', f)
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    return n === 1
  })

  // Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
  // does not make the next one skipped.
  await test('a listener that unsubscribes itself does not make the next one skipped', async () => {
    let n = 0
    const f = () => { n++ }
    let u = () => {}
    const self = () => { u() }
    const fed = federation()
    u = fed.on('factory:added', self); fed.on('factory:added', f)
    fed.addFactory('ts', makeFactory(), { languages: ['typescript'], levels: [0] })
    return n === 1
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
