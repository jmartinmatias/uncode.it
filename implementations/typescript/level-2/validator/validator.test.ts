import { validator, validatorAsync, validate, and, or, map } from './index'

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

function deepEqual(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b)
}

async function run() {
  // S1: All pass — both rules satisfied
  await test('S1: all pass', () => {
    const v = validator<number>(
      { check: x => x > 0,   message: 'positive' },
      { check: x => x < 100, message: 'under 100' },
    )
    return v(50).isOk() === true
  })

  // S2: One fails — returns error with message
  await test('S2: one fails', () => {
    const v = validator<number>({ check: x => x > 0, message: 'must be positive' })
    const result = v(-1)
    return result.isOk() === false && deepEqual(result.getErrors(), ['must be positive'])
  })

  // S3: Multiple fail — ALL errors collected (no short-circuit)
  await test('S3: multiple fail — all errors collected', () => {
    const v = validator<number>(
      { check: x => x > 0,     message: 'positive' },
      { check: x => x % 2 === 0, message: 'even' },
    )
    const result = v(-3)
    return result.isOk() === false && deepEqual(result.getErrors(), ['positive', 'even'])
  })

  // S4: Does not short-circuit — both checks run even if first fails
  await test('S4: does not short-circuit', () => {
    let count = 0
    const v = validator<number>(
      { check: x => { count++; return false }, message: 'a' },
      { check: x => { count++; return false }, message: 'b' },
    )
    v(1)
    return count === 2
  })

  // S5: Dynamic message — message is a function receiving the value
  await test('S5: dynamic message', () => {
    const v = validator<string>({
      check: x => x.length > 3,
      message: x => `"${x}" too short`,
    })
    const result = v('ab')
    return result.isOk() === false && deepEqual(result.getErrors(), ['"ab" too short'])
  })

  // S6: Empty validator — always ok
  await test('S6: empty validator always ok', () => {
    const v = validator()
    return v(42).isOk() === true && v('anything').isOk() === true
  })

  // S7: Composing validators via .and()
  await test('S7: composing validators with .and()', () => {
    const v1 = validator<number>({ check: x => x > 0,   message: 'positive' })
    const v2 = validator<number>({ check: x => x < 100, message: 'under 100' })
    const combined = v1.and(v2)
    const pass = combined(50).isOk() === true
    const fail = combined(-1)
    return pass && fail.isOk() === false && deepEqual(fail.getErrors(), ['positive'])
  })

  // S8: Object validation — multiple rules on object fields
  await test('S8: object validation', () => {
    const v = validator<{ name: string; age: number }>(
      { check: x => Boolean(x.name), message: 'name required' },
      { check: x => x.age > 0,       message: 'age positive'  },
    )
    const result = v({ name: '', age: -1 })
    return result.isOk() === false && deepEqual(result.getErrors(), ['name required', 'age positive'])
  })

  // S9: Ok returns original input via getOrElse
  await test('S9: ok returns original input', () => {
    const v = validator<number>({ check: () => true, message: 'ok' })
    return v(42).getOrElse(0) === 42
  })

  // S10: Async validator — check is async, returns Promise<result>
  await test('S10: async validator', async () => {
    const v = validatorAsync<number>({
      check: async x => x > 0,
      message: 'positive',
    })
    const result = await v(5)
    return result.isOk() === true && result.getOrElse(0) === 5
  })

  // S11: Async validator failure
  await test('S11: async validator failure', async () => {
    const v = validatorAsync<number>({
      check: async x => x > 0,
      message: 'positive',
    })
    const result = await v(-1)
    return result.isOk() === false && deepEqual(result.getErrors(), ['positive'])
  })

  // S12: .and() chains rules from both validators
  await test('S12: and() merges rules from both', () => {
    const v1 = validator<number>({ check: x => x > 0,     message: 'positive' })
    const v2 = validator<number>({ check: x => x % 2 === 0, message: 'even' })
    const combined = v1.and(v2)
    const result = combined(-3)
    return deepEqual(result.getErrors(), ['positive', 'even'])
  })

  // S13: .and() does not mutate original validators
  await test('S13: .and() does not mutate originals', () => {
    const v1 = validator<number>({ check: x => x > 0,   message: 'positive' })
    const v2 = validator<number>({ check: x => x < 100, message: 'under 100' })
    v1.and(v2)  // should not affect v1 or v2
    return v1(-1).isOk() === false && v2(200).isOk() === false
  })

  // S14: getOrElse on error returns fallback
  await test('S14: getOrElse on error returns fallback', () => {
    const v = validator<number>({ check: x => x > 0, message: 'positive' })
    return v(-1).getOrElse(99) === 99
  })

  // S15: Multiple .and() chains
  await test('S15: multiple .and() chains', () => {
    const v1 = validator<number>({ check: x => x > 0,   message: 'positive' })
    const v2 = validator<number>({ check: x => x < 100, message: 'under 100' })
    const v3 = validator<number>({ check: x => x % 2 === 0, message: 'even' })
    const combined = v1.and(v2).and(v3)
    return combined(50).isOk() === true && combined(51).isOk() === false
  })

  // Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean); this code is tested against them
  const rules = [
    { check: (x: number) => x > 0, message: 'positive' },
    { check: (x: number) => x % 2 === 0, message: (x: number) => `${x} is odd` },
    { check: (x: number) => x < 100, message: 'under 100' },
  ]
  const inputs = [-3, -2, 0, 1, 2, 50, 101, 200]
  const failing = (x: number) => rules.filter(r => !r.check(x)).map(r => (typeof r.message === 'function' ? r.message(x) : r.message))

  await test('rule: it passes exactly when every rule passes, and gives the value back as it was', () =>
    inputs.every(x => {
      const r = validator(...rules)(x)
      return r.isOk() === rules.every(rule => rule.check(x)) && (!r.isOk() || r.getOrElse(-999) === x)
    }))

  await test('rule: the messages are those of the failing rules, in order, none invented, none dropped', () =>
    inputs.every(x => validator(...rules)(x).getErrors().join('|') === failing(x).join('|')))

  await test('rule: every rule is looked at exactly once, whatever the others said', () => {
    let calls = 0
    const counted = rules.map(r => ({ ...r, check: (x: number) => { calls++; return r.check(x) } }))
    validator(...counted)(-3)
    return calls === rules.length
  })

  await test('rule: .and is the rules of both, in order; bracketing does not matter; the empty validator changes nothing', () => {
    const [a, b, c] = rules.map(r => validator(r))
    return inputs.every(x => {
      const want = failing(x).join('|')
      return a.and(b).and(c)(x).getErrors().join('|') === want
        && a.and(b.and(c))(x).getErrors().join('|') === want
        && validator<number>().and(a)(x).getErrors().join('|') === a(x).getErrors().join('|')
        && a.and(validator<number>())(x).getErrors().join('|') === a(x).getErrors().join('|')
    })
  })

  await test('rule: the async form gives the same answer as the plain form', async () => {
    const asyncRules = rules.map(r => ({ ...r, check: async (x: number) => r.check(x) }))
    for (const x of inputs) {
      const r = await validatorAsync(...asyncRules)(x)
      if (r.getErrors().join('|') !== failing(x).join('|')) return false
    }
    return true
  })

  await test('rule: an async check in the plain validator is refused, not passed unchecked', () => {
    const v = validator({ check: (async (x: number) => x > 0) as unknown as (x: number) => boolean, message: 'positive' })
    try { v(-5); return false } catch (e) { return e instanceof TypeError }
  })

  // The parts added on 24 Nov 2026 so that every language has both modes
  const [vA, vB, vC] = rules.map(r => validator(r))

  await test('rule: the two modes never disagree, and the first error is the first one collected', () =>
    inputs.every(x => {
      const all = validator(...rules)(x); const first = validator(...rules).first(x); const chain = validate(x, vA, vB, vC)
      const one = failing(x).slice(0, 1).join('|')
      return first.isOk() === all.isOk() && chain.isOk() === all.isOk()
        && first.getErrors().join('|') === one && chain.getErrors().join('|') === one
        && (!first.isOk() || first.getOrElse(-999) === x)
    }))

  await test('rule: stopping at the first failure runs nothing after it', () => {
    let ran = false
    const spy = validator<number>({ check: () => { ran = true; return true }, message: 'never' })
    return !validate(-3, vA, spy).isOk() && !ran && !and(vA, spy)(-3).isOk() && !ran && validate(7).getOrElse(0) === 7
  })

  await test('rule: and can be bracketed either way; passing nothing changes nothing', () =>
    inputs.every(x => and(and(vA, vB), vC)(x).getErrors().join('|') === and(vA, and(vB, vC))(x).getErrors().join('|')
      && and(validator<number>(), vA)(x).getErrors().join('|') === vA(x).getErrors().join('|')))

  await test('rule: or can be bracketed either way; the first pass wins; both failing keeps every message', () => {
    let ran = false
    const spy = validator<number>({ check: () => { ran = true; return true }, message: 'never' })
    const never = validator<number>({ check: () => false, message: 'never passes' })
    return inputs.every(x => {
      const left = or(or(vA, vB), vC)(x); const right = or(vA, or(vB, vC))(x)
      return left.isOk() === [vA, vB, vC].some(v => v(x).isOk()) && left.getErrors().join('|') === right.getErrors().join('|')
    }) && or(vA, spy)(5).isOk() && !ran
      && or(vA, vB)(-3).getErrors().join('|') === 'positive|-3 is odd'
      && or(vA, never)(-3).getErrors().join('|') === 'positive|never passes'
  })

  await test('rule: map changes a passed value, leaves a failure alone, and the next validator sees the change', () => {
    let ran = false
    return map(vA, x => x * 2)(4).getOrElse(0) === 8
      && inputs.every(x => map(vA, y => y)(x).getErrors().join('|') === vA(x).getErrors().join('|'))
      && !map(vA, x => { ran = true; return x })(-4).isOk() && !ran
      && validate(60, map(vA, x => x * 2), vC).getErrors().join('|') === 'under 100'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`validator: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
