import { join } from './index'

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
  // J1: Basic two-value join
  await test('J1: basic two-value join', () => {
    const result = join((a: number, b: number) => a + b)([3, 4])
    return result === 7
  })

  // J2: Spreads values as positional arguments
  await test('J2: spreads values positionally', () => {
    const args: number[] = []
    join((a: number, b: number, c: number) => { args.push(a, b, c); return 0 })([10, 20, 30])
    return args[0] === 10 && args[1] === 20 && args[2] === 30
  })

  // J3: Returns a function (curried)
  await test('J3: returns a function', () =>
    typeof join((a: number) => a) === 'function')

  // J4: Single value
  await test('J4: single value', () => {
    const result = join((x: number) => x * 2)([21])
    return result === 42
  })

  // J5: Empty array → joiner called with no arguments
  await test('J5: empty array → joiner called with no args', () => {
    let called = false
    join((...args: unknown[]) => { called = true; return args.length })([])
    return called
  })

  // J6: If joiner throws, join throws
  await test('J6: joiner throws → join throws', () => {
    try {
      join((_a: number, _b: number) => { throw new Error('join fail') })([1, 2])
      return false
    } catch (e) {
      return (e as Error).message === 'join fail'
    }
  })

  // J7: Works with string values
  await test('J7: string values', () => {
    const result = join((a: string, b: string) => a + ' ' + b)(['hello', 'world'])
    return result === 'hello world'
  })

  // J8: Works with mixed types
  await test('J8: mixed types', () => {
    const result = join((a: number, b: string, c: boolean) => `${a}-${b}-${c}`)([42, 'foo', true])
    return result === '42-foo-true'
  })

  // J9: Composable — can be called multiple times
  await test('J9: composable / reusable', () => {
    const add = join((a: number, b: number) => a + b)
    return add([1, 2]) === 3 && add([10, 20]) === 30
  })

  // J10: Three-value join
  await test('J10: three-value join', () => {
    const result = join((a: number, b: number, c: number) => a * b * c)([2, 3, 4])
    return result === 24
  })

  // J11: Returns joiner's result type
  await test('J11: returns object result', () => {
    const result = join((x: number, y: number) => ({ x, y }))([5, 6])
    return result.x === 5 && result.y === 6
  })

  // J12: Downstream of split pattern
  await test('J12: downstream of split pattern', () => {
    // Simulate split output: [doubled, incremented]
    const splitResult: [number, number] = [10, 6] // split(x*2, x+1)(5)
    const result = join((doubled: number, inc: number) => doubled + inc)(splitResult)
    return result === 16
  })

  // J13: Many values
  await test('J13: many values', () => {
    const values = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] as [number, number, number, number, number, number, number, number, number, number]
    const result = join((...args: number[]) => args.reduce((a, b) => a + b, 0))(values)
    return result === 55
  })

  // J14: Does not mutate input array
  await test('J14: does not mutate input array', () => {
    const values: [number, number] = [1, 2]
    join((a: number, b: number) => a + b)(values)
    return values[0] === 1 && values[1] === 2 && values.length === 2
  })

  // J15: Returns undefined if joiner returns undefined
  await test('J15: joiner returns undefined', () => {
    const result = join((_a: number) => undefined)([5])
    return result === undefined
  })

  // Spec S11 to S13: the rules proved in Lean (23 Nov 2026)
  await test('spec S11: a string is not a list of values', () => {
    try { (join as unknown as (j: unknown) => (v: unknown) => unknown)((a: string, b: string) => a + '|' + b)('xy'); return false }
    catch (e) { return e instanceof TypeError }
  })
  await test('spec S12: too few values are refused', () => {
    const add = join((a: number, b: number) => a + b)
    try { (add as unknown as (v: number[]) => number)([10]); return false }
    catch (e) { return e instanceof TypeError && add([10, 20]) === 30 && join(() => 'default')([]) === 'default' }
  })
  await test('spec S13: joining with "give the list back" after a split is the split', () => {
    const fns = [(x: number) => x + 1, (x: number) => x * 3, (x: number) => x - 2]
    const results = fns.map((f) => f(5))
    return JSON.stringify(join((...vs: number[]) => vs)(results)) === JSON.stringify(results)
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`join: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
