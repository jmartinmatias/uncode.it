/**
 * council --- Level 6 test suite
 */

import { council, type Council, type CouncilConfig, type LensScore, type EvaluationResult } from './council'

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

const goodCode = `
/**
 * identity -- pure function
 */
export interface Identity<T> {
  (value: T): T
}

export function identity<T>(value: T): T {
  return value
}

export default identity
`

const badCode = `let x = 1`

const spec = `Implement the identity function that returns its argument unchanged`

async function run() {
  console.log('\ncouncil --- Level 6\n')

  // ---- Creation ----

  await test('creates a council with default config', () => {
    const c = council()
    return c !== null && typeof c.evaluate === 'function' && typeof c.synthesize === 'function'
  })

  await test('creates a council with custom config', () => {
    const c = council({
      lensThreshold: 0.5,
      aggregateThreshold: 0.6,
    })
    return c !== null
  })

  // ---- Evaluation with good code ----

  await test('evaluate returns 5 scores for default council', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return result.scores.length === 5
  })

  await test('evaluate returns all lens types', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    const lenses = result.scores.map(s => s.lens)
    return lenses.includes('correctness')
        && lenses.includes('style')
        && lenses.includes('completeness')
        && lenses.includes('performance')
        && lenses.includes('composability')
  })

  await test('evaluate scores good code higher than bad code', async () => {
    const c = council()
    const goodResult = await c.evaluate(goodCode, spec, 'typescript')
    const badResult = await c.evaluate(badCode, spec, 'typescript')
    return goodResult.aggregate > badResult.aggregate
  })

  await test('evaluate passes good code', async () => {
    const c = council({ aggregateThreshold: 0.5 })
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return result.pass === true
  })

  await test('evaluate fails bad code', async () => {
    const c = council({ aggregateThreshold: 0.7 })
    const result = await c.evaluate(badCode, spec, 'typescript')
    return result.pass === false
  })

  // ---- Score structure ----

  await test('each score has lens, score, feedback, and pass fields', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return result.scores.every(s =>
      typeof s.lens === 'string'
      && typeof s.score === 'number'
      && typeof s.feedback === 'string'
      && typeof s.pass === 'boolean'
    )
  })

  await test('scores are between 0 and 1', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return result.scores.every(s => s.score >= 0 && s.score <= 1)
  })

  await test('aggregate is between 0 and 1', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return result.aggregate >= 0 && result.aggregate <= 1
  })

  // ---- Custom members ----

  await test('supports custom members with custom evaluators', async () => {
    const c = council({
      members: [
        {
          lens: 'correctness',
          weight: 2,
          evaluate: (_code, _spec, _lang) => ({
            lens: 'correctness',
            score: 0.95,
            feedback: 'Perfect',
            pass: true,
          }),
        },
        {
          lens: 'style',
          weight: 1,
          evaluate: (_code, _spec, _lang) => ({
            lens: 'style',
            score: 0.8,
            feedback: 'Good style',
            pass: true,
          }),
        },
      ],
    })
    const result = await c.evaluate('code', 'spec', 'ts')
    return result.scores.length === 2
  })

  await test('custom weights affect aggregate score', async () => {
    const c1 = council({
      members: [
        { lens: 'correctness', weight: 10, evaluate: () => ({ lens: 'correctness', score: 1.0, feedback: '', pass: true }) },
        { lens: 'style', weight: 1, evaluate: () => ({ lens: 'style', score: 0.0, feedback: '', pass: false }) },
      ],
    })
    const c2 = council({
      members: [
        { lens: 'correctness', weight: 1, evaluate: () => ({ lens: 'correctness', score: 1.0, feedback: '', pass: true }) },
        { lens: 'style', weight: 10, evaluate: () => ({ lens: 'style', score: 0.0, feedback: '', pass: false }) },
      ],
    })
    const r1 = await c1.evaluate('code', 'spec', 'ts')
    const r2 = await c2.evaluate('code', 'spec', 'ts')
    // Heavy weight on correctness (1.0) should give higher aggregate than heavy weight on style (0.0)
    return r1.aggregate > r2.aggregate
  })

  // ---- Synthesis ----

  await test('synthesize returns feedback string', () => {
    const c = council()
    const scores: LensScore[] = [
      { lens: 'correctness', score: 0.9, feedback: 'Good', pass: true },
      { lens: 'style', score: 0.3, feedback: 'Poor style', pass: false },
    ]
    const feedback = c.synthesize(scores)
    return typeof feedback === 'string' && feedback.length > 0
  })

  await test('synthesize includes failing lenses in feedback', () => {
    const c = council()
    const scores: LensScore[] = [
      { lens: 'correctness', score: 0.9, feedback: 'Good', pass: true },
      { lens: 'style', score: 0.3, feedback: 'Needs formatting', pass: false },
      { lens: 'completeness', score: 0.2, feedback: 'Missing features', pass: false },
    ]
    const feedback = c.synthesize(scores)
    return feedback.includes('style') && feedback.includes('completeness')
  })

  await test('synthesize returns positive message when all pass', () => {
    const c = council()
    const scores: LensScore[] = [
      { lens: 'correctness', score: 0.9, feedback: 'Good', pass: true },
      { lens: 'style', score: 0.8, feedback: 'Fine', pass: true },
    ]
    const feedback = c.synthesize(scores)
    return feedback.includes('met') || feedback.includes('All')
  })

  // ---- Lens threshold ----

  await test('lens threshold determines pass/fail for individual scores', async () => {
    const c = council({
      lensThreshold: 0.9,
      members: [
        { lens: 'correctness', evaluate: () => ({ lens: 'correctness', score: 0.85, feedback: '', pass: true }) },
      ],
    })
    const result = await c.evaluate('code', 'spec', 'ts')
    // Score 0.85 is below lens threshold 0.9, so pass should be false
    return result.scores[0].pass === false
  })

  // ---- Evaluation result shape ----

  await test('evaluation result has feedback string', async () => {
    const c = council()
    const result = await c.evaluate(goodCode, spec, 'typescript')
    return typeof result.feedback === 'string'
  })

  // ---- Found while writing the council's rules (29 Nov 2026) ----

  await test('each member is asked once', async () => {
    let n = 0
    const c = council({ members: [{ lens: 'correctness', weight: 1, evaluate: () => { n++; return { lens: 'correctness', score: 0.9, feedback: '', pass: true } } }] })
    await c.evaluate('code', 'spec', 'ts')
    return n === 1
  })

  await test('a score out of range is held', async () => {
    const c = council({ members: [{ lens: 'correctness', weight: 1, evaluate: () => ({ lens: 'correctness', score: 1.7, feedback: '', pass: true }) }] })
    const r = await c.evaluate('code', 'spec', 'ts')
    return r.aggregate === 1 && r.scores[0]!.score === 1
  })

  await test('a lone member that throws scores 0, the evaluation does not reject', async () => {
    const c = council({ members: [{ lens: 'style', weight: 1, evaluate: () => { throw new Error('down') } }] })
    const r = await c.evaluate('code', 'spec', 'ts')
    return r.scores[0]!.score === 0 && !r.pass
  })

  await test('a member that throws scores 0, the others count', async () => {
    const c = council({ members: [
      { lens: 'correctness', weight: 1, evaluate: () => ({ lens: 'correctness', score: 0.8, feedback: '', pass: true }) },
      { lens: 'style', weight: 1, evaluate: () => { throw new Error('down') } },
    ] })
    const r = await c.evaluate('code', 'spec', 'ts')
    return r.scores[1]!.score === 0 && !r.scores[1]!.pass && Math.abs(r.aggregate - 0.4) < 1e-9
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
