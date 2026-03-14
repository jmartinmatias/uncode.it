import { matcher, MatchError } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else     { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

// Simple pipe helper
// eslint-disable-next-line @typescript-eslint/no-explicit-any
function pipe<T>(...fns: Array<(arg: any) => any>): (input: T) => any {
  return (input: T) => fns.reduce((acc, fn) => fn(acc), input)
}

async function run() {
  // S1: First match wins — positive number
  await test('S1: first match wins', () => {
    const m = matcher<number, string>()
      .when(x => x > 0, () => 'positive')
      .when(x => x < 0, () => 'negative')
      .otherwise(() => 'zero')
      .build()
    return m(5) === 'positive'
  })

  // S2: Second match — negative number
  await test('S2: second match', () => {
    const m = matcher<number, string>()
      .when(x => x > 0, () => 'positive')
      .when(x => x < 0, () => 'negative')
      .otherwise(() => 'zero')
      .build()
    return m(-3) === 'negative'
  })

  // S3: Otherwise / default case
  await test('S3: otherwise (default case)', () => {
    const m = matcher<number, string>()
      .when(x => x > 0, () => 'positive')
      .when(x => x < 0, () => 'negative')
      .otherwise(() => 'zero')
      .build()
    return m(0) === 'zero'
  })

  // S4: No match, no otherwise — throws MatchError
  await test('S4: no match and no otherwise — throws MatchError', () => {
    const m = matcher<number, string>()
      .when(() => false, () => 'nope')
      .build()
    try {
      m(1)
      return false
    } catch (e) {
      return e instanceof MatchError
    }
  })

  // S5: Value (equality) matching
  await test('S5: value matching (equality)', () => {
    const m = matcher<string, string>()
      .when('hello', () => 'greeting')
      .when('bye',   () => 'farewell')
      .build()
    return m('hello') === 'greeting' && m('bye') === 'farewell'
  })

  // S6: Handler receives the matched value
  await test('S6: handler receives input value', () => {
    const m = matcher<number, number>()
      .when(() => true, x => x * 2)
      .build()
    return m(5) === 10
  })

  // S7: Short-circuits — second predicate is never called when first matches
  await test('S7: short-circuits on first match', () => {
    let count = 0
    const m = matcher<number, string>()
      .when(x => { count++; return true },  () => 'a')
      .when(x => { count++; return true },  () => 'b')
      .build()
    m(1)
    return count === 1
  })

  // S8: Composable in pipe
  await test('S8: composable in pipe', () => {
    const t = pipe(
      (x: number) => x + 1,
      matcher<number, string>()
        .when(x => x > 5, () => 'big')
        .otherwise(() => 'small')
        .build(),
    )
    return t(5) === 'big'
  })

  // S9: Immutable builder — otherwise does not affect original
  await test('S9: immutable builder (.otherwise does not mutate)', () => {
    const m1 = matcher<number, string>().when(x => x > 0, () => 'pos')
    const m2 = m1.otherwise(() => 'other')
    // m1 has no otherwise, so m1.build()(0) must throw
    let m1Threw = false
    try { m1.build()(0) } catch (e) { m1Threw = e instanceof MatchError }
    const m2Result = m2.build()(0) === 'other'
    return m1Threw && m2Result
  })

  // S10: Complex patterns — Array, string, and other
  await test('S10: complex patterns (Array / string / other)', () => {
    const m = matcher<unknown, string>()
      .when((x: unknown) => Array.isArray(x),       () => 'array')
      .when((x: unknown) => typeof x === 'string',  () => 'string')
      .otherwise(() => 'other')
      .build()
    return m([1]) === 'array' && m('hi') === 'string' && m(42) === 'other'
  })

  // S11: .when() chained many times
  await test('S11: multiple .when() cases', () => {
    const m = matcher<number, string>()
      .when(1, () => 'one')
      .when(2, () => 'two')
      .when(3, () => 'three')
      .otherwise(() => 'many')
      .build()
    return m(1) === 'one' && m(2) === 'two' && m(3) === 'three' && m(99) === 'many'
  })

  // S12: Predicate receives the original value
  await test('S12: predicate receives original value', () => {
    const seen: number[] = []
    const m = matcher<number, string>()
      .when(x => { seen.push(x); return true }, () => 'matched')
      .build()
    m(42)
    return seen.length === 1 && seen[0] === 42
  })

  // S13: MatchError message includes the type (value redacted for security)
  await test('S13: MatchError contains type info (value redacted)', () => {
    const m = matcher<number, string>().when(() => false, () => 'x').build()
    try {
      m(99)
      return false
    } catch (e) {
      return e instanceof MatchError && (e as MatchError).message.includes('number')
    }
  })

  // S14: Boolean value matching
  await test('S14: boolean value matching', () => {
    const m = matcher<boolean, string>()
      .when(true,  () => 'yes')
      .when(false, () => 'no')
      .build()
    return m(true) === 'yes' && m(false) === 'no'
  })

  // S15: Builder independence — two builders from the same root diverge correctly
  await test('S15: two branches from same root are independent', () => {
    const root = matcher<number, string>().when(x => x > 0, () => 'pos')
    const withDefault  = root.otherwise(() => 'other')
    const withoutDefault = root  // no default

    let threw = false
    try { withoutDefault.build()(-1) } catch (e) { threw = e instanceof MatchError }

    return threw && withDefault.build()(-1) === 'other'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`matcher: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
