/**
 * pipeline — Level 3 test suite
 */

import { pipeline } from './pipeline'
import { validator } from '../../level-2/validator/index'

let passed = 0
let failed = 0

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
  // ── Basic 3-stage pipeline ───────────────────────────────────────────────
  await test('basic 3-stage pipeline produces correct output', async () => {
    const p = pipeline<number>()
      .stage('double', (n) => (n as number) * 2)
      .stage('add10', (n) => (n as number) + 10)
      .stage('stringify', (n) => `result:${n}`)
      .build()

    const result = await p.run(5)
    return result.kind === 'ok' && (result as any).value === 'result:20'
  })

  // ── Stage failure stops pipeline with PipelineError ──────────────────────
  await test('stage failure stops pipeline and returns PipelineError', async () => {
    const p = pipeline<number>()
      .stage('double', (n) => (n as number) * 2)
      .stage('fail', () => { throw new Error('boom') })
      .stage('never', (n) => n)
      .build()

    const result = await p.run(5)
    if (result.kind === 'ok') return false
    const err = (result as any).error
    return err.stage === 'fail' && err.error instanceof Error && err.error.message === 'boom'
  })

  // ── Rollback runs in reverse for completed stages ─────────────────────────
  await test('rollback runs in reverse for completed stages', async () => {
    const rollbackLog: string[] = []

    const p = pipeline<number>()
      .stage('s1', (n) => (n as number) + 1, {
        rollback: () => { rollbackLog.push('rollback:s1') },
      })
      .stage('s2', (n) => (n as number) + 1, {
        rollback: () => { rollbackLog.push('rollback:s2') },
      })
      .stage('s3', () => { throw new Error('s3 fail') }, {
        rollback: () => { rollbackLog.push('rollback:s3') },
      })
      .build()

    const result = await p.run(0)
    // s1 and s2 completed; s3 failed
    return (
      result.kind === 'err' &&
      rollbackLog.length === 2 &&
      rollbackLog[0] === 'rollback:s2' &&
      rollbackLog[1] === 'rollback:s1'
    )
  })

  // ── Validation rejects invalid input ─────────────────────────────────────
  await test('validation rejects invalid input and errors the stage', async () => {
    const isPositive = validator<unknown>({
      check: (v) => typeof v === 'number' && (v as number) > 0,
      message: 'must be positive',
    })

    const p = pipeline<number>()
      .stage('check-positive', (n) => n, { validate: isPositive as any })
      .build()

    const result = await p.run(-5)
    if (result.kind === 'ok') return false
    const err = (result as any).error
    return err.stage === 'check-positive'
  })

  // ── Retry on failure ──────────────────────────────────────────────────────
  await test('retry retries stage N times before failing', async () => {
    let attempts = 0

    const p = pipeline<number>()
      .stage('flaky', () => {
        attempts++
        if (attempts < 3) throw new Error('not yet')
        return 'done'
      }, { retry: 3 })
      .build()

    const result = await p.run(0)
    return result.kind === 'ok' && attempts === 3
  })

  // ── runDry returns stage names ────────────────────────────────────────────
  await test('runDry returns stage names without executing', async () => {
    let sideEffect = false

    const p = pipeline<number>()
      .stage('parse', (n) => { sideEffect = true; return n })
      .stage('transform', (n) => n)
      .stage('output', (n) => n)
      .build()

    const names = p.runDry(42)
    return (
      !sideEffect &&
      names.length === 3 &&
      names[0] === 'parse' &&
      names[1] === 'transform' &&
      names[2] === 'output'
    )
  })

  // ── Events fired correctly ────────────────────────────────────────────────
  await test('events fired correctly for successful pipeline', async () => {
    const events: string[] = []

    const p = pipeline<number>()
      .stage('s1', (n) => (n as number) + 1)
      .stage('s2', (n) => (n as number) + 1)
      .build()

    p.on('stage:start', () => events.push('stage:start'))
    p.on('stage:complete', () => events.push('stage:complete'))
    p.on('pipeline:complete', () => events.push('pipeline:complete'))

    await p.run(0)

    return (
      events.filter(e => e === 'stage:start').length === 2 &&
      events.filter(e => e === 'stage:complete').length === 2 &&
      events.filter(e => e === 'pipeline:complete').length === 1
    )
  })

  await test('events fired correctly for failed pipeline', async () => {
    const events: string[] = []

    const p = pipeline<number>()
      .stage('s1', (n) => (n as number) + 1)
      .stage('s2', () => { throw new Error('fail') })
      .build()

    p.on('stage:start', () => events.push('stage:start'))
    p.on('stage:complete', () => events.push('stage:complete'))
    p.on('stage:error', () => events.push('stage:error'))
    p.on('pipeline:error', () => events.push('pipeline:error'))

    await p.run(0)

    return (
      events.filter(e => e === 'stage:start').length === 2 &&
      events.filter(e => e === 'stage:complete').length === 1 &&
      events.filter(e => e === 'stage:error').length === 1 &&
      events.filter(e => e === 'pipeline:error').length === 1
    )
  })

  await test('onError handler called with PipelineError', async () => {
    let caught: any = null

    const p = pipeline<number>()
      .stage('fail', () => { throw new Error('caught me') })
      .onError((err) => { caught = err })
      .build()

    await p.run(0)
    return caught !== null && caught.stage === 'fail'
  })

  await test('immutable: .stage() returns new pipeline, original unchanged', async () => {
    const base = pipeline<number>().stage('s1', (n) => n)
    const extended = (base as any).stage('s2', (n: unknown) => (n as number) + 100)

    const baseBuilt = (base as any).build()
    const extBuilt = (extended as any).build()

    const baseDry = baseBuilt.runDry(0)
    const extDry = extBuilt.runDry(0)

    return baseDry.length === 1 && extDry.length === 2
  })

  // Found while writing the pipeline's rules (29 Nov 2026, BUGS rows 213-216).
  await test('pipelines built from one builder do not share listeners', async () => {
    const base = pipeline<number>().stage('a', (x) => (x as number) + 1)
    const p1 = base.build()
    const p2 = base.stage('b', (x) => x).build()
    const heard: string[] = []
    p1.on('pipeline:complete', () => { heard.push('p1') })
    await p2.run(1)
    const before = heard.length
    await p1.run(1)
    return before === 0 && heard.join() === 'p1'
  })

  await test('a retry count is rounded down', async () => {
    let tries = 0
    await pipeline<number>().stage('f', () => { tries++; throw new Error('no') }, { retry: 1.5 }).build().run(1)
    return tries === 2
  })

  // Decision 5, 30 Nov 2026 (BUGS row 218): a rollback gets the input and the error, as the spec says,
  // and the stage's output as a third argument.
  await test('a rollback gets the input, the error and then the output', async () => {
    const seen: unknown[][] = []
    const p = pipeline()
      .stage('s1', (n: any) => n + 1, { rollback: (i, e, o) => { seen.push([i, (e as any).stage, o]) } })
      .stage('s2', () => { throw new Error('boom') })
      .build()
    const result = await p.run(1)
    return result.kind !== 'ok' && seen.length === 1 && seen[0][0] === 1 && seen[0][1] === 's2' && seen[0][2] === 2
  })

  console.log(`\n${passed} passed, ${failed} failed`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
