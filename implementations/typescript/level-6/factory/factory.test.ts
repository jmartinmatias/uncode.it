/**
 * factory --- Level 6 test suite
 */

import { factory, type Factory, type FactoryConfig, type BuildResult } from './factory'
import { agent, type Agent } from '../../level-5/agent/agent'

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

function minimalConfig(overrides: Partial<FactoryConfig> = {}): FactoryConfig {
  return {
    languages: ['typescript'],
    levels: [0],
    primitives: { 0: ['identity'] },
    maxRetries: 2,
    ...overrides,
  }
}

function scoringBuilder(score: number) {
  return (_lang: string, _level: number, primitive: string): Agent => {
    return agent({
      name: `builder-${primitive}`,
      tools: [{
        name: 'generate',
        description: 'generate',
        execute: () => `export function ${primitive}(x) { return x }`,
      }],
      planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
    })
  }
}

function scoringEvaluator(score: number) {
  return (_lang: string, _level: number, _primitive: string): Agent => {
    return agent({
      name: `evaluator-${_primitive}`,
      tools: [{
        name: 'evaluate',
        description: 'evaluate',
        execute: () => ({ score, feedback: score >= 0.8 ? 'Good' : 'Needs work' }),
      }],
      planner: { plan: () => [{ name: 's1', tool: 'evaluate', input: {} }] },
    })
  }
}

async function run() {
  console.log('\nfactory --- Level 6\n')

  // ---- Creation ----

  await test('creates a factory with config', () => {
    const f = factory(minimalConfig())
    return f !== null && typeof f.build === 'function'
  })

  await test('status returns all primitives in pending state', () => {
    const f = factory(minimalConfig({
      primitives: { 0: ['identity', 'pipe'] },
    }))
    const s = f.status()
    return s['typescript:L0:identity']?.state === 'pending'
        && s['typescript:L0:pipe']?.state === 'pending'
  })

  // ---- Single build ----

  await test('build() succeeds when evaluator scores above threshold', async () => {
    const f = factory(minimalConfig({
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
      lockThreshold: 0.8,
    }))
    const result = await f.build('typescript', 0, 'identity')
    return result.ok === true && (result.score ?? 0) >= 0.8
  })

  await test('build() fails when evaluator scores below threshold after retries', async () => {
    const f = factory(minimalConfig({
      maxRetries: 2,
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.3),
      lockThreshold: 0.8,
    }))
    const result = await f.build('typescript', 0, 'identity')
    // Changed 29 Nov 2026: maxRetries counts the tries after the first, so 2 retries are 3 tries
    // (it was 2 tries, and maxRetries 0 meant no try at all).
    return result.ok === false && result.attempts === 3
  })

  await test('build() retries on low score', async () => {
    let attempts = 0
    const f = factory(minimalConfig({
      maxRetries: 3,
      builderAgent: (_l, _lv, prim) => {
        attempts++
        return agent({
          name: `builder-${prim}`,
          tools: [{
            name: 'generate',
            description: 'generate',
            execute: () => `export function ${prim}(x) { return x }`,
          }],
          planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
        })
      },
      evaluatorAgent: scoringEvaluator(0.4),
      lockThreshold: 0.8,
    }))
    await f.build('typescript', 0, 'identity')
    // Changed 29 Nov 2026: 3 retries are 4 tries (it was 3).
    return attempts === 4
  })

  await test('build() stores code in result', async () => {
    const f = factory(minimalConfig({
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    const result = await f.build('typescript', 0, 'identity')
    return result.code !== undefined && result.code.includes('identity')
  })

  // ---- Status tracking ----

  await test('status updates to locked after successful build', async () => {
    const f = factory(minimalConfig({
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.95),
    }))
    await f.build('typescript', 0, 'identity')
    const s = f.status()
    return s['typescript:L0:identity']?.state === 'locked'
  })

  await test('status updates to failed after exhausted retries', async () => {
    const f = factory(minimalConfig({
      maxRetries: 1,
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.2),
    }))
    await f.build('typescript', 0, 'identity')
    const s = f.status()
    return s['typescript:L0:identity']?.state === 'failed'
  })

  // ---- Build level ----

  await test('buildLevel() builds all primitives for a level', async () => {
    const f = factory(minimalConfig({
      primitives: { 0: ['identity', 'pipe'] },
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    const results = await f.buildLevel('typescript', 0)
    return results.length === 2 && results.every(r => r.ok)
  })

  await test('buildLevel() returns empty for unknown level', async () => {
    const f = factory(minimalConfig())
    const results = await f.buildLevel('typescript', 99)
    return results.length === 0
  })

  // ---- Build all ----

  await test('buildAll() processes all levels and languages', async () => {
    const f = factory({
      languages: ['typescript', 'go'],
      levels: [0, 1],
      primitives: { 0: ['identity'], 1: ['pipe'] },
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    })
    const results = await f.buildAll()
    // 2 languages x 2 levels x 1 primitive = 4
    return results.length === 4
  })

  // ---- Events ----

  await test('emits build:start event', async () => {
    let startEvent = false
    const f = factory(minimalConfig({
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    f.on('build:start', () => { startEvent = true })
    await f.build('typescript', 0, 'identity')
    return startEvent
  })

  await test('emits build:lock event on success', async () => {
    let lockEvent = false
    const f = factory(minimalConfig({
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    f.on('build:lock', () => { lockEvent = true })
    await f.build('typescript', 0, 'identity')
    return lockEvent
  })

  await test('emits build:fail event on failure', async () => {
    let failEvent = false
    const f = factory(minimalConfig({
      maxRetries: 1,
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.2),
    }))
    f.on('build:fail', () => { failEvent = true })
    await f.build('typescript', 0, 'identity')
    return failEvent
  })

  await test('on() returns working unsubscribe', async () => {
    const events: number[] = []
    const f = factory(minimalConfig({
      primitives: { 0: ['a', 'b'] },
      builderAgent: scoringBuilder(1.0),
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    const unsub = f.on('build:start', () => events.push(1))
    await f.build('typescript', 0, 'a')
    unsub()
    await f.build('typescript', 0, 'b')
    return events.length === 1
  })

  // ---- Locked primitive skip ----

  await test('skips already-locked primitives', async () => {
    let buildCount = 0
    const f = factory(minimalConfig({
      builderAgent: (_l, _lv, prim) => {
        buildCount++
        return scoringBuilder(1.0)(_l, _lv, prim)
      },
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    await f.build('typescript', 0, 'identity')
    await f.build('typescript', 0, 'identity')
    return buildCount === 1
  })

  // ---- Spec reader ----

  await test('passes spec to builder agent', async () => {
    let receivedSpec = ''
    const f = factory(minimalConfig({
      readSpec: (_level, prim) => `Build the ${prim} primitive`,
      builderAgent: (_l, _lv, prim) => {
        return agent({
          name: `builder-${prim}`,
          tools: [{
            name: 'generate',
            description: 'generate',
            execute: (input) => {
              receivedSpec = String(input.task ?? '')
              return `export function ${prim}() {}`
            },
          }],
          planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
        })
      },
      evaluatorAgent: scoringEvaluator(0.9),
    }))
    await f.build('typescript', 0, 'identity')
    return receivedSpec.includes('Build the identity primitive')
  })

  // ---- Found while writing the factory's rules (29 Nov 2026) ----

  await test('no retries is one try', async () => {
    const f = factory(minimalConfig({ maxRetries: 0, builderAgent: scoringBuilder(1.0), evaluatorAgent: scoringEvaluator(0.9), lockThreshold: 0.8 }))
    const r = await f.build('typescript', 0, 'identity')
    return r.ok === true && r.attempts === 1
  })

  await test('a level that is not all locked stops the levels above it', async () => {
    const built: string[] = []
    const f = factory({
      languages: ['ts'], levels: [0, 1], primitives: { 0: ['low'], 1: ['high'] }, maxRetries: 0, lockThreshold: 0.8,
      builderAgent: (_l, _lv, prim) => { built.push(prim); return scoringBuilder(1.0)(_l, _lv, prim) },
      evaluatorAgent: (_l, _lv, prim) => scoringEvaluator(prim === 'low' ? 0.1 : 0.9)(_l, _lv, prim),
    })
    await f.buildAll()
    return JSON.stringify(built) === '["low"]'
  })

  // ---- Summary ----
  // Added 29 Nov 2026: the emitter's rule (level 2): unsubscribing touches no one else, and doing it
  // twice changes nothing more. Until this day one function subscribed twice lost both subscriptions
  // when one unsubscribe was called twice.
  await test('one unsubscribe called twice leaves the other subscription', async () => {
    let n = 0
    const f = () => { n++ }
    const fa = factory(minimalConfig({ builderAgent: scoringBuilder(1.0), evaluatorAgent: scoringEvaluator(0.9) }))
    const u = fa.on('build:start', f); fa.on('build:start', f); u(); u()
    await fa.build('typescript', 0, 'identity')
    return n === 1
  })

  // Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
  await test('a listener that throws does not stop the others or the call', async () => {
    let n = 0
    const f = () => { n++ }
    const bad = () => { throw new Error('listener fault') }
    const fa = factory(minimalConfig({ builderAgent: scoringBuilder(1.0), evaluatorAgent: scoringEvaluator(0.9) }))
    fa.on('build:start', bad); fa.on('build:start', f)
    await fa.build('typescript', 0, 'identity')
    return n === 1
  })

  // Added 29 Nov 2026: the list is copied before it is gone over, so a listener that unsubscribes itself
  // does not make the next one skipped.
  await test('a listener that unsubscribes itself does not make the next one skipped', async () => {
    let n = 0
    const f = () => { n++ }
    let u = () => {}
    const self = () => { u() }
    const fa = factory(minimalConfig({ builderAgent: scoringBuilder(1.0), evaluatorAgent: scoringEvaluator(0.9) }))
    u = fa.on('build:start', self); fa.on('build:start', f)
    await fa.build('typescript', 0, 'identity')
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
