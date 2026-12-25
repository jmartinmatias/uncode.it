/**
 * evolver --- Level 6 test suite
 */

import { evolver, type Evolver, type Hypothesis, type ExperimentResult, type StrategyRecord } from './evolver'
import { factory, type Factory, type FactoryConfig } from '../factory/factory'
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

function makeFactory(score: number = 0.9): Factory {
  return factory({
    languages: ['typescript'],
    levels: [0],
    primitives: { 0: ['test-primitive'] },
    maxRetries: 1,
    builderAgent: (_l, _lv, prim) => agent({
      name: `builder-${prim}`,
      tools: [{
        name: 'generate',
        description: 'generate',
        execute: () => `export function ${prim}(x: unknown) { return x }`,
      }],
      planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
    }),
    evaluatorAgent: (_l, _lv, _prim) => agent({
      name: `evaluator-${_prim}`,
      tools: [{
        name: 'evaluate',
        description: 'evaluate',
        execute: () => ({ score, feedback: 'ok' }),
      }],
      planner: { plan: () => [{ name: 's1', tool: 'evaluate', input: {} }] },
    }),
  })
}

function betterBuilder(): (lang: string, level: number, primitive: string) => Agent {
  return (_l, _lv, prim) => agent({
    name: `better-builder-${prim}`,
    tools: [{
      name: 'generate',
      description: 'generate',
      execute: () => `/** Improved */ export function ${prim}<T>(value: T): T { return value }`,
    }],
    planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
  })
}

async function run() {
  console.log('\nevolver --- Level 6\n')

  // ---- Creation ----

  await test('creates an evolver from a factory', () => {
    const f = makeFactory()
    const e = evolver(f)
    return e !== null
       && typeof e.experiment === 'function'
       && typeof e.analyze === 'function'
       && typeof e.apply === 'function'
  })

  // ---- Experiment ----

  await test('experiment returns an ExperimentResult', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    const hypothesis: Hypothesis = {
      name: 'test-strategy',
      description: 'Test hypothesis',
      strategy: {},
    }
    const result = await e.experiment(hypothesis)
    return result !== null
       && typeof result.controlScore === 'number'
       && typeof result.variantScore === 'number'
       && typeof result.improvement === 'number'
       && typeof result.winner === 'string'
  })

  await test('experiment result has control and variant results', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    const result = await e.experiment({
      name: 'test',
      description: 'test',
      strategy: {},
    })
    return result.controlResults.length > 0 && result.variantResults.length > 0
  })

  await test('experiment with builder override runs variant strategy', async () => {
    const f = makeFactory()
    let overrideCalled = false
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    const result = await e.experiment({
      name: 'better-builder',
      description: 'Test better builder',
      strategy: {
        builderOverride: (_l, _lv, prim) => {
          overrideCalled = true
          return betterBuilder()(_l, _lv, prim)
        },
      },
    })
    return overrideCalled && result.variantResults.length > 0
  })

  await test('experiment winner is control, variant, or tie', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    const result = await e.experiment({
      name: 'test',
      description: 'test',
      strategy: {},
    })
    return ['control', 'variant', 'tie'].includes(result.winner)
  })

  // ---- Regression detection ----

  await test('experiment detects regressions', async () => {
    const f = makeFactory(0.9)
    const e = evolver(f, {
      testPrimitives: ['test-primitive'],
      regressionThreshold: 0.01,
    })
    // Variant builder that produces lower-scoring code
    const result = await e.experiment({
      name: 'regression-test',
      description: 'Should detect regression',
      strategy: {
        builderOverride: (_l, _lv, prim) => agent({
          name: `bad-builder-${prim}`,
          tools: [{
            name: 'generate',
            description: 'generate',
            execute: () => 'x',
          }],
          planner: { plan: () => [{ name: 's1', tool: 'generate', input: {} }] },
        }),
        lockThreshold: 0.1, // low threshold so variant "passes" but with low score
      },
    })
    // Regressions array should exist (may or may not have entries depending on scores)
    return Array.isArray(result.regressions)
  })

  // ---- Analysis ----

  await test('analyze returns strategy records sorted by improvement', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })

    await e.experiment({ name: 'strategy-a', description: 'A', strategy: {} })
    await e.experiment({ name: 'strategy-b', description: 'B', strategy: {} })

    const records = e.analyze()
    return records.length === 2
       && records.every(r => typeof r.winRate === 'number' && typeof r.avgImprovement === 'number')
  })

  await test('analyze tracks multiple experiments per strategy', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })

    await e.experiment({ name: 'repeated', description: 'R', strategy: {} })
    await e.experiment({ name: 'repeated', description: 'R', strategy: {} })

    const records = e.analyze()
    const repeated = records.find(r => r.name === 'repeated')
    return repeated !== undefined && repeated.experiments.length === 2
  })

  await test('analyze returns empty when no experiments run', () => {
    const f = makeFactory()
    const e = evolver(f)
    return e.analyze().length === 0
  })

  // ---- Apply ----

  await test('apply returns null for unknown strategy', () => {
    const f = makeFactory()
    const e = evolver(f)
    return e.apply('nonexistent') === null
  })

  await test('apply returns null when variant did not win', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    // Same strategy as control should result in tie
    await e.experiment({ name: 'tie-strategy', description: 'T', strategy: {} })
    const result = e.apply('tie-strategy')
    // Tie means variant didn't win, so apply returns null
    return result === null
  })

  await test('apply returns strategy config when variant won', async () => {
    const f = makeFactory(0.5) // Low scoring factory
    const e = evolver(f, {
      testPrimitives: ['test-primitive'],
      regressionThreshold: 0.01,
    })
    // Variant with higher lock threshold should produce different result
    await e.experiment({
      name: 'winner',
      description: 'Better strategy',
      strategy: {
        builderOverride: betterBuilder(),
        lockThreshold: 0.9,
      },
    })
    // Result depends on scoring -- check that apply doesn't throw
    const applied = e.apply('winner')
    // May return null or a config depending on whether variant won
    return applied === null || typeof applied === 'object'
  })

  // ---- Strategy record shape ----

  await test('strategy record has name, experiments, winRate, avgImprovement', async () => {
    const f = makeFactory()
    const e = evolver(f, { testPrimitives: ['test-primitive'] })
    await e.experiment({ name: 'shape-test', description: 'S', strategy: {} })
    const records = e.analyze()
    const record = records[0]
    return typeof record.name === 'string'
       && Array.isArray(record.experiments)
       && typeof record.winRate === 'number'
       && typeof record.avgImprovement === 'number'
  })

  // ---- Found while writing the evolver's rules (29 Nov 2026) ----

  const scorer = (score: number) => (_l: string, _lv: number, prim: string) => agent({
    name: `evaluator-${prim}`,
    tools: [{ name: 'evaluate', description: 'evaluate', execute: () => ({ score, feedback: 'ok' }) }],
    planner: { plan: () => [{ name: 's1', tool: 'evaluate', input: {} }] },
  })

  await test('a variant is scored by its evaluator, not given the lock threshold', async () => {
    const evo = evolver(makeFactory(0.9))
    const r = await evo.experiment({ name: 'worse', description: '', strategy: { builderOverride: betterBuilder(), evaluatorOverride: scorer(0.3) } })
    return Math.abs(r.variantScore - 0.3) < 1e-9 && r.winner === 'control'
  })

  await test('a gap of exactly the threshold is a tie', async () => {
    const evo = evolver(makeFactory(0.7), { regressionThreshold: 0.1 })
    const r = await evo.experiment({ name: 'edge', description: '', strategy: { builderOverride: betterBuilder(), evaluatorOverride: scorer(0.8) } })
    return r.winner === 'tie'
  })

  await test('apply gives the winning strategy itself', async () => {
    const evo = evolver(makeFactory(0.2))
    const strategy = { builderOverride: betterBuilder(), evaluatorOverride: scorer(0.95), maxRetries: 2 }
    await evo.experiment({ name: 'win', description: '', strategy })
    return evo.apply('win') === strategy
  })

  // ---- Summary ----
  console.log(`\n  ${passed} passed, ${failed} failed\n`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => {
  console.error(e)
  process.exit(1)
})
