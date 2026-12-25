import { map, mapAsync } from './index'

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

function arraysEqual<T>(a: T[], b: T[]): boolean {
  if (a.length !== b.length) return false
  return a.every((v, i) => v === b[i])
}

async function run() {
  // S1: Basic number transform
  await test('S1: double numbers', () =>
    arraysEqual(map((x: number) => x * 2)([1, 2, 3]), [2, 4, 6]))

  // S2: String transform
  await test('S2: string transform', () =>
    arraysEqual(map((s: string) => s.toUpperCase())(['a', 'b', 'c']), ['A', 'B', 'C']))

  // S3: Preserves length
  await test('S3: preserves length', () => {
    const result = map((x: number) => x + 1)([10, 20, 30, 40])
    return result.length === 4
  })

  // S4: Preserves order
  await test('S4: preserves order', () => {
    const result = map((x: number, i: number) => i)([100, 200, 300])
    return arraysEqual(result, [0, 1, 2])
  })

  // S5: fn receives index as second arg
  await test('S5: fn receives index', () => {
    const result = map((x: number, i: number) => `${i}:${x}`)([10, 20, 30])
    return arraysEqual(result, ['0:10', '1:20', '2:30'])
  })

  // S6: Does not mutate original
  await test('S6: no mutation', () => {
    const input = [1, 2, 3]
    map((x: number) => x * 99)(input)
    return arraysEqual(input, [1, 2, 3])
  })

  // S7: Empty array → empty array
  await test('S7: empty array → empty array', () => {
    const result = map((x: number) => x * 2)([])
    return result.length === 0 && Array.isArray(result)
  })

  // S8: If fn throws, map throws
  await test('S8: fn throws → map throws', () => {
    try {
      map((x: number) => { if (x === 2) throw new Error('boom'); return x })([1, 2, 3])
      return false
    } catch (e) {
      return (e as Error).message === 'boom'
    }
  })

  // S9: Curried — map(fn) returns a function
  await test('S9: returns a function', () =>
    typeof map((x: number) => x) === 'function')

  // S10: Composable
  await test('S10: composable', () => {
    const double = map((x: number) => x * 2)
    const addOne = map((x: number) => x + 1)
    const result = addOne(double([1, 2, 3]))
    return arraysEqual(result, [3, 5, 7])
  })

  // S11: Object transform
  await test('S11: object transform', () => {
    const users = [{ name: 'alice', age: 25 }, { name: 'bob', age: 30 }]
    const names = map((u: { name: string; age: number }) => u.name)(users)
    return arraysEqual(names, ['alice', 'bob'])
  })

  // S12: mapAsync basic
  await test('S12: mapAsync basic', async () => {
    const result = await mapAsync(async (x: number) => x * 2)([1, 2, 3])
    return arraysEqual(result, [2, 4, 6])
  })

  // S13: mapAsync preserves order
  await test('S13: mapAsync preserves order', async () => {
    // Simulate different resolution times
    const result = await mapAsync((x: number) =>
      new Promise<number>(res => setTimeout(() => res(x * 10), x === 1 ? 50 : 0))
    )([1, 2, 3])
    return arraysEqual(result, [10, 20, 30])
  })

  // S14: mapAsync with sync fn
  await test('S14: mapAsync accepts sync fn', async () => {
    const result = await mapAsync((x: number) => x + 100)([1, 2, 3])
    return arraysEqual(result, [101, 102, 103])
  })

  // S15: mapAsync empty array
  await test('S15: mapAsync empty → empty', async () => {
    const result = await mapAsync(async (x: number) => x)([])
    return result.length === 0
  })

  // S16: mapAsync propagates errors
  await test('S16: mapAsync error propagates', async () => {
    try {
      await mapAsync(async (x: number) => { if (x === 2) throw new Error('async fail'); return x })([1, 2, 3])
      return false
    } catch (e) {
      return (e as Error).message === 'async fail'
    }
  })

  // S17: Returns new array, not same reference
  await test('S17: returns new array', () => {
    const input = [1, 2, 3]
    const result = map((x: number) => x)(input)
    return result !== input
  })

  // S18: Single element array
  await test('S18: single element', () =>
    arraysEqual(map((x: number) => x * 3)([7]), [21]))

  // S19: Boolean transform
  await test('S19: boolean transform', () => {
    const result = map((x: number) => x > 2)([1, 2, 3, 4])
    return arraysEqual(result, [false, false, true, true])
  })

  // S20: Nested arrays
  await test('S20: nested arrays', () => {
    const result = map((arr: number[]) => arr.length)([[1, 2], [3], [4, 5, 6]])
    return arraysEqual(result, [2, 1, 3])
  })

  // Spec S13, S15: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: fn is called exactly once per element, in order', () => {
    const seen: string[] = []
    const out = map((x: string) => { seen.push(x); return x.toUpperCase() })(['a', 'b', 'c'])
    return seen.join('') === 'abc' && out.join('') === 'ABC'
  })
  await test('spec S15: a plain function that returns a promise is waited for', async () => {
    const out = await mapAsync((x: number) => Promise.resolve(x + 1))([1, 2])
    return out.length === 2 && out[0] === 2 && out[1] === 3
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`map: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
