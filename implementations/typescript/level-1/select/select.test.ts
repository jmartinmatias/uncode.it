import { select, selectAsync } from './index'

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
  // S1: First matching case wins
  await test('S1: first matching case', () => {
    const fn = select<number, string>([
      { when: x => x < 0, then: () => 'negative' },
      { when: x => x === 0, then: () => 'zero' },
      { when: x => x > 0, then: () => 'positive' },
    ])
    return fn(5) === 'positive'
  })

  // S2: Zero value matched correctly
  await test('S2: zero matched correctly', () => {
    const fn = select<number, string>([
      { when: x => x < 0, then: () => 'negative' },
      { when: x => x === 0, then: () => 'zero' },
      { when: x => x > 0, then: () => 'positive' },
    ])
    return fn(0) === 'zero'
  })

  // S3: No match, no default → undefined
  await test('S3: no match, no default → undefined', () => {
    const fn = select<number, string>([
      { when: x => x > 100, then: () => 'big' },
    ])
    return fn(5) === undefined
  })

  // S4: No match, with default → default result
  await test('S4: no match with default', () => {
    const fn = select<number, string>(
      [{ when: x => x > 100, then: () => 'big' }],
      () => 'other'
    )
    return fn(5) === 'other'
  })

  // S5: Short-circuits — only first match executes
  await test('S5: short-circuits after first match', () => {
    let callCount = 0
    const fn = select<number, string>([
      { when: x => x > 0, then: () => 'first' },
      { when: x => { callCount++; return x > 0 }, then: () => 'second' },
    ])
    fn(5)
    return callCount === 0
  })

  // S6: Input passed to `then`
  await test('S6: input passed to then branch', () => {
    const fn = select<number, number>([
      { when: x => x > 0, then: x => x * 10 },
    ])
    return fn(7) === 70
  })

  // S7: Input passed to default
  await test('S7: input passed to default', () => {
    const fn = select<number, number>(
      [{ when: x => x > 100, then: x => x }],
      x => x * -1
    )
    return fn(5) === -5
  })

  // S8: Object input matching
  await test('S8: object input', () => {
    type User = { role: string; age: number }
    const fn = select<User, string>([
      { when: u => u.role === 'admin', then: () => 'admin access' },
      { when: u => u.age >= 18, then: () => 'user access' },
      { when: () => true, then: () => 'denied' },
    ])
    return fn({ role: 'guest', age: 20 }) === 'user access'
  })

  // S9: String input
  await test('S9: string input', () => {
    const fn = select<string, string>([
      { when: s => s === 'a', then: () => 'alpha' },
      { when: s => s === 'b', then: () => 'beta' },
      { when: s => s === 'g', then: () => 'gamma' },
    ])
    return fn('g') === 'gamma'
  })

  // S10: Empty cases list → undefined
  await test('S10: empty cases → undefined', () => {
    const fn = select<number, string>([])
    return fn(42) === undefined
  })

  // S11: Empty cases with default → default
  await test('S11: empty cases with default', () => {
    const fn = select<number, string>([], () => 'fallback')
    return fn(42) === 'fallback'
  })

  // S12: No mutation of input
  await test('S12: no mutation of input', () => {
    const input = { value: 5 }
    const fn = select<{ value: number }, object>([
      { when: obj => obj.value > 0, then: obj => ({ ...obj, value: 99 }) },
    ])
    fn(input)
    return input.value === 5
  })

  // S13: Returns a function
  await test('S13: returns a function', () => {
    const fn = select<number, string>([{ when: x => x > 0, then: () => 'yes' }])
    return typeof fn === 'function'
  })

  // S14: Composable — output feeds next select
  await test('S14: composable', () => {
    const classify = select<number, string>([
      { when: x => x < 0, then: () => 'negative' },
      { when: x => x === 0, then: () => 'zero' },
    ], () => 'positive')

    const describe = select<string, string>([
      { when: s => s === 'negative', then: () => 'below zero' },
      { when: s => s === 'zero', then: () => 'nothing' },
    ], () => 'above zero')

    const result = describe(classify(-3) as string)
    return result === 'below zero'
  })

  // S15: Multiple cases, only first fires
  await test('S15: overlapping conditions, first wins', () => {
    const fn = select<number, string>([
      { when: x => x > 0, then: () => 'first' },
      { when: x => x > 5, then: () => 'second' },
    ])
    return fn(10) === 'first'
  })

  // S16: Async basic
  await test('S16: async basic match', async () => {
    const fn = selectAsync<number, string>([
      { when: async x => x < 0, then: async () => 'negative' },
      { when: async x => x === 0, then: async () => 'zero' },
      { when: async x => x > 0, then: async () => 'positive' },
    ])
    return await fn(-5) === 'negative'
  })

  // S17: Async no match with default
  await test('S17: async no match with default', async () => {
    const fn = selectAsync<number, string>(
      [{ when: async x => x > 100, then: async () => 'big' }],
      async () => 'other'
    )
    return await fn(5) === 'other'
  })

  // S18: Async no match no default → undefined
  await test('S18: async no match, no default → undefined', async () => {
    const fn = selectAsync<number, string>([
      { when: async x => x > 100, then: async () => 'big' },
    ])
    return await fn(5) === undefined
  })

  // S19: Async short-circuits
  await test('S19: async short-circuits', async () => {
    let callCount = 0
    const fn = selectAsync<number, string>([
      { when: async x => x > 0, then: async () => 'first' },
      { when: async x => { callCount++; return x > 0 }, then: async () => 'second' },
    ])
    await fn(5)
    return callCount === 0
  })

  // S20: Async error propagates from when
  await test('S20: async error in when propagates', async () => {
    try {
      const fn = selectAsync<number, string>([
        { when: async () => { throw new Error('when-fail') }, then: async () => 'ok' },
      ])
      await fn(1)
      return false
    } catch (e) {
      return (e as Error).message === 'when-fail'
    }
  })

  // S21: Async error propagates from then
  await test('S21: async error in then propagates', async () => {
    try {
      const fn = selectAsync<number, string>([
        { when: async () => true, then: async () => { throw new Error('then-fail') } },
      ])
      await fn(1)
      return false
    } catch (e) {
      return (e as Error).message === 'then-fail'
    }
  })

  // Spec S11 to S13: the rules proved in Lean (23 Nov 2026)
  await test('spec S11: after the first match no later test is looked at', () => {
    const calls = [0, 0, 0]
    let defaulted = false
    const c = (i: number, hit: boolean) => ({ when: (_x: number) => { calls[i]++; return hit }, then: (_x: number) => 'case' + i })
    const r = select([c(0, true), c(1, true), c(2, false)], () => { defaulted = true; return 'default' })(1)
    return r === 'case0' && calls.join(',') === '1,0,0' && !defaulted
  })
  await test('spec S12: two lists of cases, one after the other', () => {
    const a = [{ when: (x: number) => x < 0, then: () => 'negative' }]
    const b = [{ when: (x: number) => x > 100, then: () => 'big' }]
    const d = () => 'other'
    return [-5, 500, 7].every((x) => select([...a, ...b], d)(x) === (select(a)(x) ?? select(b, d)(x)))
  })
  await test('spec S13: a plain function that returns a promise is waited for', async () => {
    const r = await selectAsync([
      { when: (_x: number) => Promise.resolve(false), then: () => 'first' },
      { when: (_x: number) => Promise.resolve(true), then: () => Promise.resolve('second') },
    ])(1)
    return r === 'second'
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`select: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
