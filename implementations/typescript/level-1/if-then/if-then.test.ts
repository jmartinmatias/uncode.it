import { ifThen, ifThenAsync } from './index'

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
  // S1: Basic true path
  await test('S1: true path', () => ifThen((x: number) => x > 0, x => x * 2)(5) === 10)

  // S2: Basic false path with else
  await test('S2: false path with else', () =>
    ifThen((x: number) => x > 0, () => "positive", () => "negative")(-3) === "negative")

  // S3: False path without else
  await test('S3: false path, no else → undefined', () =>
    ifThen((x: number) => x > 0, x => x * 2)(-1) === undefined)

  // S4: Object input
  await test('S4: object input', () =>
    ifThen((obj: {age: number}) => obj.age >= 18, () => "adult", () => "minor")({age: 18}) === "adult")

  // S5: Does not mutate input
  await test('S5: no mutation', () => {
    const input = { value: 5 }
    ifThen((obj: {value: number}) => obj.value > 0, obj => ({ ...obj, value: 99 }))(input)
    return input.value === 5
  })

  // S6: Composability
  await test('S6: composable', () => {
    const step1 = ifThen((x: number) => x > 0, x => x * 2)(5)
    return ifThen((x: number) => x > 5, () => "big", () => "small")(step1 as number) === "big"
  })

  // S7: Strings
  await test('S7: strings', () =>
    ifThen((s: string) => s.length > 3, s => s.toUpperCase(), s => s)("hi") === "hi")

  // S8: Arrays
  await test('S8: arrays', () =>
    ifThen((arr: number[]) => arr.length > 0, arr => arr[0], () => null)([42, 7]) === 42)

  // S9: Falsy 0 treated as false
  await test('S9: falsy 0 → false branch', () =>
    ifThen(() => (0 as unknown as boolean), () => "yes", () => "no")(null) === "no")

  // S10: Async variant
  await test('S10: async basic', async () => {
    const result = await ifThenAsync(async (x: number) => x > 0, async x => x * 2)(5)
    return result === 10
  })

  // S11: Async error propagates
  await test('S11: async error propagates', async () => {
    try {
      await ifThenAsync(async () => { throw new Error('fail') }, async () => 'ok')(5)
      return false
    } catch (e) {
      return (e as Error).message === 'fail'
    }
  })

  // S12: Returns a function
  await test('S12: returns function', () =>
    typeof ifThen((x: number) => x > 0, x => x) === 'function')

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`if-then: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
