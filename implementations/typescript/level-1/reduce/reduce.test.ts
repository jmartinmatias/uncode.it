import { reduce, reduceAsync } from './index'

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
  // S1: Sum with initial value
  await test('S1: sum with initial value', () =>
    reduce((acc: number, x: number) => acc + x, 0)([1, 2, 3, 4]) === 10)

  // S2: Product with initial value
  await test('S2: product with initial value', () =>
    reduce((acc: number, x: number) => acc * x, 1)([2, 3, 4]) === 24)

  // S3: Sum without initial value
  await test('S3: sum without initial value', () =>
    reduce((acc: number, x: number) => acc + x)([1, 2, 3, 4]) === 10)

  // S4: Empty collection with initial value → returns initial value
  await test('S4: empty collection with init → returns init', () =>
    reduce((acc: number, x: number) => acc + x, 42)([]) === 42)

  // S5: Empty collection without initial value → throws TypeError
  await test('S5: empty no init → throws TypeError', () => {
    try {
      reduce((acc: number, x: number) => acc + x)([])
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S6: Single element without initial value → returns element, reducer NOT called
  await test('S6: single element no init → element returned, reducer not called', () => {
    let called = false
    const result = reduce((acc: number, x: number) => { called = true; return acc + x })([42])
    return result === 42 && !called
  })

  // S7: Single element with initial value → reducer called once
  await test('S7: single element with init → reducer called once', () => {
    let callCount = 0
    const result = reduce((acc: number, x: number) => { callCount++; return acc + x }, 10)([5])
    return result === 15 && callCount === 1
  })

  // S8: Does not mutate original collection
  await test('S8: no mutation', () => {
    const input = [1, 2, 3]
    reduce((acc: number, x: number) => acc + x, 0)(input)
    return input.length === 3 && input[0] === 1 && input[1] === 2 && input[2] === 3
  })

  // S9: Index passed correctly to reducer (with init)
  await test('S9: index passed to reducer', () => {
    const indices: number[] = []
    reduce((acc: number, x: number, i: number) => { indices.push(i); return acc + x }, 0)([10, 20, 30])
    return indices.length === 3 && indices[0] === 0 && indices[1] === 1 && indices[2] === 2
  })

  // S10: String concatenation with initial value
  await test('S10: string concat with init', () =>
    reduce((acc: string, s: string) => acc + s, '')(['a', 'b', 'c']) === 'abc')

  // S11: String concatenation without initial value
  await test('S11: string concat no init', () =>
    reduce((acc: string, s: string) => acc + s)(['hello', ' ', 'world']) === 'hello world')

  // S12: Returns a function (curried)
  await test('S12: returns function', () =>
    typeof reduce((acc: number, x: number) => acc + x, 0) === 'function')

  // S13: Composable — result of reduce feeds another reduce
  await test('S13: composable', () => {
    const sum = reduce((acc: number, x: number) => acc + x, 0)
    const doubled = sum([1, 2, 3]) * 2
    return doubled === 12
  })

  // S14: Collect into object (different A and B types)
  await test('S14: collect into object (A ≠ B)', () => {
    const result = reduce(
      (acc: Record<string, number>, x: number) => ({ ...acc, [String(x)]: x * 2 }),
      {} as Record<string, number>
    )([1, 2, 3])
    return result['1'] === 2 && result['2'] === 4 && result['3'] === 6
  })

  // S15: Count occurrences
  await test('S15: count occurrences', () => {
    const result = reduce(
      (acc: number, x: string) => x === 'a' ? acc + 1 : acc,
      0
    )(['a', 'b', 'a', 'c', 'a'])
    return result === 3
  })

  // S16: Max value without initial value
  await test('S16: max value no init', () =>
    reduce((acc: number, x: number) => x > acc ? x : acc)([3, 1, 4, 1, 5, 9, 2, 6]) === 9)

  // S17: Flatten array
  await test('S17: flatten array', () => {
    const result = reduce(
      (acc: number[], arr: number[]) => [...acc, ...arr],
      [] as number[]
    )([[1, 2], [3, 4], [5]])
    return result.length === 5 && result[0] === 1 && result[2] === 3 && result[4] === 5
  })

  // S18: reduceAsync basic
  await test('S18: reduceAsync basic', async () => {
    const result = await reduceAsync(async (acc: number, x: number) => acc + x, 0)([1, 2, 3])
    return result === 6
  })

  // S19: reduceAsync is sequential (order preserved)
  await test('S19: reduceAsync sequential', async () => {
    const order: number[] = []
    await reduceAsync(async (acc: number, x: number) => {
      order.push(x)
      return acc + x
    }, 0)([1, 2, 3])
    return order[0] === 1 && order[1] === 2 && order[2] === 3
  })

  // S20: reduceAsync empty no init → throws TypeError
  await test('S20: reduceAsync empty no init → throws', async () => {
    try {
      await reduceAsync(async (acc: number, x: number) => acc + x)([])
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S21: reduceAsync error propagates
  await test('S21: reduceAsync error propagates', async () => {
    try {
      await reduceAsync(async (acc: number, x: number) => {
        if (x === 2) throw new Error('async fail')
        return acc + x
      }, 0)([1, 2, 3])
      return false
    } catch (e) {
      return (e as Error).message === 'async fail'
    }
  })

  // Spec S13 to S15: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: an ordinary two-argument reducer works', () => {
    return reduce((acc: number, x: number) => acc + x, 0)([1, 2, 3]) === 6
  })
  await test('spec S14: an explicit undefined start value is a start value', () => {
    const add = (acc: number | undefined, x: number) => (acc ?? 100) + x
    return (reduce as (...a: unknown[]) => (c: number[]) => unknown)(add, undefined)([1, 2]) === 103
  })
  await test('spec S15: a plain function that returns a promise is waited for', async () => {
    return (await reduceAsync((acc: number, x: number) => Promise.resolve(acc + x), 0)([1, 2, 3])) === 6
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`reduce: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
