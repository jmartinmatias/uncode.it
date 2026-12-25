import { matcher, shape, MatchError } from './index'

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

  // ── Rules proved in Lean (matcher section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  const sign = () => matcher<number, string>().when(x => x > 0, () => 'pos').when(x => x < 0, () => 'neg')
  await test('R1: the first case that fits decides; later cases and the default do not matter', () => {
    const m = matcher<number, string>().when(x => x > 10, () => 'big').when(x => x > 0, () => 'pos').when(x => x > 10, () => 'never')
    return m.otherwise(() => 'd').build()(50) === 'big' && m.otherwise(() => 'd').build()(5) === 'pos' && m.otherwise(() => 'other default').build()(50) === 'big'
  })
  await test('R2: nothing fits: the default decides, and without one it is a MatchError', () => {
    let threw = false
    try { sign().build()(0) } catch (e) { threw = e instanceof MatchError }
    return sign().otherwise(() => 'zero').build()(0) === 'zero' && threw
  })
  await test('R3: a value pattern fits that value and no other, and is the test "is it this value?"', () => {
    const byValue = matcher<unknown, string>().when(5, () => 'five').otherwise(() => 'no').build()
    const byTest = matcher<unknown, string>().when((x: unknown) => Object.is(x, 5), () => 'five').otherwise(() => 'no').build()
    return [5, 6, '5', NaN, null].every(v => byValue(v) === byTest(v)) && byValue(5) === 'five' && byValue('5') === 'no'
      && matcher<number, string>().when(NaN, () => 'nan').otherwise(() => 'no').build()(NaN) === 'nan'
  })
  await test('R4: adding cases at the end never changes an answer already given', () => {
    const base = sign(), more = base.when(() => true, () => 'late').otherwise(() => 'd')
    return [5, -5].every(v => base.build()(v) === more.build()(v)) && more.build()(0) === 'late'
  })
  await test('R5: a shadowed case never decides: taking it out changes no answer', () => {
    const withDead = matcher<number, string>().when(() => true, () => 'all').when(5, () => 'dead').otherwise(() => 'd').build()
    const without = matcher<number, string>().when(() => true, () => 'all').otherwise(() => 'd').build()
    return [5, 6, -1].every(v => withDead(v) === without(v))
  })
  await test('R6: tests stop at the first fit; the builder is never changed by building on it', () => {
    let tests = 0
    const m = matcher<number, string>().when(() => { tests++; return false }, () => 'a').when(() => { tests++; return true }, () => 'b').when(() => { tests++; return true }, () => 'c').build()
    const m1 = sign(); m1.otherwise(() => 'other'); m1.when(() => true, () => 'x')
    let threw = false
    try { m1.build()(0) } catch { threw = true }
    return m(1) === 'b' && tests === 2 && threw
  })
  await test('R7: matching does not change the value', () => {
    const value = Object.freeze({ a: [1, 2] })
    return matcher<typeof value, number>().when(v => v.a.length === 2, v => v.a.length).build()(value) === 2 && value.a.length === 2
  })

  // ── Shapes (added 24 Nov 2026): a pattern for a value made of parts.
  const isNum = (v: unknown) => typeof v === 'number', isStr = (v: unknown) => typeof v === 'string'
  await test('H1: a list shape fits a list of the same length whose items fit one by one', () => {
    const pair = shape([isStr, isNum])
    return pair(['a', 1]) && !pair(['a', 'b']) && !pair(['a']) && !pair(['a', 1, 2]) && !pair('a1') && !pair(null)
      && shape([])([]) && !shape([])([1])
  })
  await test('H2: a shape of plain values fits exactly that list', () => {
    const s = shape([1, 'x', NaN])
    return s([1, 'x', NaN]) && !s([1, 'x', 0]) && !s([1, 'y', NaN]) && !s([1, 'x'])
  })
  await test('H3: a record shape fits when every named field fits, and ignores the others', () => {
    const circle = shape({ kind: 'circle', r: isNum })
    return circle({ kind: 'circle', r: 2 }) && circle({ kind: 'circle', r: 2, colour: 'red' })
      && !circle({ kind: 'square', r: 2 }) && !circle({ kind: 'circle' }) && !circle(null) && !circle(5)
  })
  await test('H4: shapes nest', () => {
    const s = shape({ at: [isNum, isNum], tags: [isStr], owner: { name: isStr } })
    return s({ at: [1, 2], tags: ['a'], owner: { name: 'n', age: 3 } }) && !s({ at: [1, 'x'], tags: ['a'], owner: { name: 'n' } })
      && !s({ at: [1, 2], tags: ['a'], owner: {} })
  })
  await test('H5: a shape is a test like any other: the first case whose shape fits decides', () => {
    const m = matcher<unknown, string>()
      .when(shape({ kind: 'circle', r: isNum }), () => 'circle')
      .when(shape({ kind: isStr }), () => 'some shape')
      .when(shape([isNum, isNum]), () => 'point')
      .otherwise(() => 'other').build()
    return m({ kind: 'circle', r: 1 }) === 'circle' && m({ kind: 'square' }) === 'some shape' && m([1, 2]) === 'point' && m([1]) === 'other'
  })
  await test('H6: the handler gets the whole value, and matching does not change it', () => {
    const value = Object.freeze({ kind: 'circle', r: 2 })
    return matcher<typeof value, number>().when(shape({ kind: 'circle' }), v => v.r * 2).build()(value) === 4
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  // matcher_a_failed_test_ends_the_match, matcher_a_failure_after_the_fit_is_not_seen
  await test('rule: a test that fails ends the match with its error; one after the fit is never called', () => {
    const boom = (): boolean => { throw new Error('test failed') }
    const failsFirst = matcher<number, string>().when((n) => n < 0, () => 'negative').when(boom, () => 'never').otherwise(() => 'other').build()
    let message = ''
    try { failsFirst(5) } catch (e) { message = (e as Error).message }
    const fitsFirst = matcher<number, string>().when((n) => n > 0, () => 'positive').when(boom, () => 'never').build()
    return message === 'test failed' && failsFirst(-1) === 'negative' && fitsFirst(5) === 'positive'
  })

  console.log(`matcher: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
