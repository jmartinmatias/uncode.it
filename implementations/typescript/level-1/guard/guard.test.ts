import { guard, guardAsync } from './index'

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
  // S1: All conditions pass → ok: true with value
  await test('S1: all pass → ok: true', () => {
    const validate = guard<number>([
      { check: x => x > 0, message: 'must be positive' },
      { check: x => x < 100, message: 'must be < 100' },
    ])
    const result = validate(42)
    return result.ok === true && result.ok && result.value === 42
  })

  // S2: One condition fails → ok: false with that error
  await test('S2: one fail → ok: false', () => {
    const validate = guard<number>([
      { check: x => x > 0, message: 'must be positive' },
    ])
    const result = validate(-5)
    return result.ok === false && !result.ok && result.errors.length === 1 && result.errors[0] === 'must be positive'
  })

  // S3: Multiple conditions fail → collects ALL errors (no short-circuit)
  await test('S3: multiple fails collected', () => {
    const validate = guard<number>([
      { check: x => x > 0, message: 'must be positive' },
      { check: x => x % 2 === 0, message: 'must be even' },
      { check: x => x < 100, message: 'must be < 100' },
    ])
    const result = validate(-3)
    return result.ok === false && !result.ok &&
      result.errors.length === 2 &&
      result.errors.includes('must be positive') &&
      result.errors.includes('must be even')
  })

  // S4: Empty conditions → always passes
  await test('S4: empty conditions → always ok', () => {
    const validate = guard<string>([])
    const result = validate('anything')
    return result.ok === true && result.ok && result.value === 'anything'
  })

  // S5: Returns the original value on success (not a copy)
  await test('S5: returns original value reference', () => {
    const obj = { name: 'Alice', age: 30 }
    const validate = guard<typeof obj>([
      { check: o => o.age >= 18, message: 'must be adult' },
    ])
    const result = validate(obj)
    return result.ok === true && result.ok && result.value === obj
  })

  // S6: Does not mutate input
  await test('S6: no mutation', () => {
    const input = { score: 50 }
    const validate = guard<typeof input>([
      { check: o => o.score > 0, message: 'score must be positive' },
    ])
    validate(input)
    return input.score === 50
  })

  // S7: Object input with multiple checks
  await test('S7: object multi-check', () => {
    type User = { name: string; age: number; email: string }
    const validate = guard<User>([
      { check: u => u.name.length > 0, message: 'name required' },
      { check: u => u.age >= 18, message: 'must be adult' },
      { check: u => u.email.includes('@'), message: 'invalid email' },
    ])
    const result = validate({ name: 'Bob', age: 25, email: 'bob@example.com' })
    return result.ok === true && result.ok && result.value.name === 'Bob'
  })

  // S8: All conditions fail
  await test('S8: all conditions fail', () => {
    const validate = guard<number>([
      { check: x => x > 10, message: 'too small' },
      { check: x => x > 20, message: 'still too small' },
      { check: x => x > 30, message: 'way too small' },
    ])
    const result = validate(5)
    return result.ok === false && !result.ok && result.errors.length === 3
  })

  // S9: String input
  await test('S9: string input', () => {
    const validate = guard<string>([
      { check: s => s.length >= 3, message: 'too short' },
      { check: s => s.length <= 20, message: 'too long' },
      { check: s => /^[a-z]/i.test(s), message: 'must start with letter' },
    ])
    const r1 = validate('hello')
    const r2 = validate('hi')
    return r1.ok === true && r2.ok === false && !r2.ok && r2.errors[0] === 'too short'
  })

  // S10: guard returns a reusable function
  await test('S10: returns reusable function', () => {
    const validate = guard<number>([
      { check: x => x > 0, message: 'must be positive' },
    ])
    const r1 = validate(1)
    const r2 = validate(-1)
    return r1.ok === true && r2.ok === false
  })

  // S11: Error messages preserve order of failed conditions
  await test('S11: error order matches condition order', () => {
    const validate = guard<number>([
      { check: x => x > 100, message: 'first' },
      { check: x => x > 200, message: 'second' },
      { check: x => x > 300, message: 'third' },
    ])
    const result = validate(50)
    return result.ok === false && !result.ok &&
      result.errors[0] === 'first' &&
      result.errors[1] === 'second' &&
      result.errors[2] === 'third'
  })

  // S12: Array input
  await test('S12: array input', () => {
    const validate = guard<number[]>([
      { check: arr => arr.length > 0, message: 'cannot be empty' },
      { check: arr => arr.every(x => x >= 0), message: 'all must be non-negative' },
    ])
    const r1 = validate([1, 2, 3])
    const r2 = validate([])
    const r3 = validate([-1, 2])
    return r1.ok === true &&
      r2.ok === false && !r2.ok && r2.errors[0] === 'cannot be empty' &&
      r3.ok === false && !r3.ok && r3.errors[0] === 'all must be non-negative'
  })

  // S13: Async variant — all pass
  await test('S13: guardAsync all pass', async () => {
    const validate = guardAsync<number>([
      { check: async x => x > 0, message: 'must be positive' },
      { check: x => x < 100, message: 'must be < 100' },
    ])
    const result = await validate(42)
    return result.ok === true && result.ok && result.value === 42
  })

  // S14: Async variant — multiple fails collected
  await test('S14: guardAsync multiple fails', async () => {
    const validate = guardAsync<number>([
      { check: async x => x > 0, message: 'must be positive' },
      { check: async x => x > 10, message: 'must be > 10' },
    ])
    const result = await validate(-5)
    return result.ok === false && !result.ok &&
      result.errors.length === 2 &&
      result.errors.includes('must be positive') &&
      result.errors.includes('must be > 10')
  })

  // S15: Async variant — collects all errors
  await test('S15: guardAsync collects all errors', async () => {
    const validate = guardAsync<string>([
      { check: async s => s.length > 0, message: 'empty' },
      { check: async s => s.startsWith('A'), message: 'must start with A' },
      { check: s => s.endsWith('Z'), message: 'must end with Z' },
    ])
    const result = await validate('hello')
    return result.ok === false && !result.ok &&
      result.errors.includes('must start with A') &&
      result.errors.includes('must end with Z') &&
      !result.errors.includes('empty')
  })

  // S16: Passing exact boundary values
  await test('S16: boundary conditions', () => {
    const validate = guard<number>([
      { check: x => x >= 0, message: 'must be >= 0' },
      { check: x => x <= 100, message: 'must be <= 100' },
    ])
    const r1 = validate(0)
    const r2 = validate(100)
    const r3 = validate(101)
    return r1.ok === true && r2.ok === true &&
      r3.ok === false && !r3.ok && r3.errors[0] === 'must be <= 100'
  })

  // Spec S11 to S14: the rules proved in Lean (23 Nov 2026)
  await test('spec S11: a check that throws has not passed, and guard does not throw', () => {
    const g = guard<string | null>([
      { check: (x) => (x as string).length > 0, message: 'must not be empty' },
      { check: (x) => x !== null, message: 'must not be null' },
    ])
    const r = g(null)
    return !r.ok && r.errors.length === 2 && r.errors[0].startsWith('must not be empty') && r.errors[1] === 'must not be null' && g('ok').ok
  })
  await test('spec S12: every condition is looked at, once, in order', () => {
    const calls = [0, 0, 0]
    const c = (i: number, pass: boolean) => ({ check: (_x: number) => { calls[i]++; return pass }, message: 'c' + i })
    const r = guard([c(0, false), c(1, false), c(2, true)])(1)
    return !r.ok && r.errors.join(',') === 'c0,c1' && calls.join(',') === '1,1,1'
  })
  await test('spec S13: a plain function that returns a promise is waited for', async () => {
    const r = await guardAsync([{ check: (_x: number) => Promise.resolve(false), message: 'always fails' }])(1)
    return !r.ok && r.errors[0] === 'always fails'
  })
  await test('spec S14: two guards are one guard with all the conditions', () => {
    const a = [{ check: (x: number) => x > 0, message: 'positive' }]
    const b = [{ check: (x: number) => x % 2 === 0, message: 'even' }]
    return [4, 3, -3].every((x) => {
      const both = guard([...a, ...b])(x), ra = guard(a)(x), rb = guard(b)(x)
      const errs = [...(ra.ok ? [] : ra.errors), ...(rb.ok ? [] : rb.errors)]
      return both.ok === (ra.ok && rb.ok) && (both.ok || both.errors.join() === errs.join())
    })
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`guard: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
