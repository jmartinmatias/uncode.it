import { pipe, pipeAsync } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

async function run() {
  // S1: Two functions
  await test('S1: two functions', () => pipe((x: number) => x + 1, x => x * 2)(5) === 12)

  // S2: Three functions
  await test('S2: three functions', () =>
    pipe((x: number) => x.toString(), (s: string) => s.length, (n: number) => n > 2)(1234) === true)

  // S3: Single function
  await test('S3: single function', () => pipe((x: number) => x * 2)(5) === 10)

  // S4: Empty pipe = identity
  await test('S4: empty pipe (identity)', () => pipe()(5) === 5)

  // S5: Type flows (string → length number)
  await test('S5: type flows', () => pipe((n: number) => n.toString(), (s: string) => s.length)(42) === 2)

  // S6: Different types at each stage
  await test('S6: mixed types', () =>
    pipe((n: number) => ({ value: n }), (obj: {value: number}) => obj.value > 0, (b: boolean) => b ? "yes" : "no")(5) === "yes")

  // S7: Does not execute eagerly
  await test('S7: lazy execution', () => {
    let ran = false
    const fn = pipe(() => { ran = true; return 1 })
    if (ran) return false
    fn(0)
    return ran
  })

  // S8: Left-to-right order
  await test('S8: left-to-right', () =>
    pipe((x: string) => x + "A", (x: string) => x + "B")("") === "AB")

  // S9: Async pipe
  await test('S9: pipeAsync', async () => {
    const result = await pipeAsync(async (x: number) => x + 1, async (x: number) => x * 2)(5)
    return result === 12
  })

  // S10: Mixed sync/async in pipeAsync
  await test('S10: pipeAsync mixed sync/async', async () => {
    const result = await pipeAsync((x: number) => x + 1, async (x: number) => x * 2)(5)
    return result === 12
  })

  // S11: Error propagation
  await test('S11: error propagation', () => {
    let fn2called = false
    try {
      pipe(() => { throw new Error('fail') }, () => { fn2called = true; return 1 })(0)
      return false
    } catch (e) {
      return !fn2called && (e as Error).message === 'fail'
    }
  })

  // S12: Large chain (8 functions)
  await test('S12: large chain (8 fns)', () =>
    pipe(
      (x: number) => x + 1,  // 1
      (x: number) => x + 1,  // 2
      (x: number) => x + 1,  // 3
      (x: number) => x + 1,  // 4
      (x: number) => x + 1,  // 5
      (x: number) => x + 1,  // 6
      (x: number) => x + 1,  // 7
      (x: number) => x + 1,  // 8
    )(0) === 8)

  // Spec S13, S14: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: pipes join end to end', () => {
    const f = (x: unknown) => (x as number) + 1, g = (x: unknown) => (x as number) * 3, h = (x: unknown) => (x as number) - 2
    return pipe(pipe(f, g), pipe(h))(5) === pipe(f, g, h)(5) && pipe(f, g, h)(5) === 16
  })
  await test('spec S14: a plain function that returns a promise is waited for', async () => {
    return (await pipeAsync((x: unknown) => Promise.resolve((x as number) + 1), (x: unknown) => (x as number) * 2)(1)) === 4
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`pipe: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
