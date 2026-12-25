import {
  some, none, isSome, isNone,
  unwrap, unwrapOr,
  map, flatMap, filter,
  fold, equals,
  fromNullable, toNullable,
} from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const result = await fn()
    if (result) { passed++; console.log(`✅ ${name}`) }
    else        { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

async function run() {
  // S1: some wraps value
  await test('S1: some wraps value', () => {
    const o = some(42)
    return isSome(o) && !isNone(o) && o.value === 42
  })

  // S2: none is absent
  await test('S2: none is absent', () => {
    const o = none()
    return isNone(o) && !isSome(o)
  })

  // S3: map on some
  await test('S3: map on some', () => {
    const o = map(some(5), x => x * 2)
    return isSome(o) && o.value === 10
  })

  // S4: map on none — fn not called
  await test('S4: map on none — fn not called', () => {
    let called = false
    const o = map(none(), (_x: never) => { called = true; return _x })
    return !called && isNone(o)
  })

  // S5: unwrapOr on some
  await test('S5: unwrapOr on some', () => {
    return unwrapOr(some(42), 0) === 42
  })

  // S6: unwrapOr on none
  await test('S6: unwrapOr on none', () => {
    return unwrapOr(none(), 0) === 0
  })

  // S7: flatMap
  await test('S7a: flatMap some → some', () => {
    const o = flatMap(some(5), x => x > 0 ? some(x * 2) : none())
    return isSome(o) && o.value === 10
  })

  await test('S7b: flatMap some → none', () => {
    const o = flatMap(some(-1), x => x > 0 ? some(x * 2) : none())
    return isNone(o)
  })

  await test('S7c: flatMap none — fn not called', () => {
    let called = false
    const o = flatMap(none(), (_x: never) => { called = true; return some(_x) })
    return !called && isNone(o)
  })

  // S8: falsy values are valid some
  await test('S8: falsy values are valid some', () => {
    return isSome(some(0)) && some(0).value === 0
      && isSome(some('')) && some('').value === ''
      && isSome(some(false)) && some(false).value === false
  })

  // S9: fromNullable — null/undefined become none
  await test('S9a: fromNullable with null', () => {
    return isNone(fromNullable(null))
  })

  await test('S9b: fromNullable with undefined', () => {
    return isNone(fromNullable(undefined))
  })

  await test('S9c: fromNullable with value', () => {
    const o = fromNullable(42)
    return isSome(o) && o.value === 42
  })

  await test('S9d: fromNullable with 0 (falsy but not null)', () => {
    const o = fromNullable(0)
    return isSome(o) && o.value === 0
  })

  // S10: filter
  await test('S10a: filter — predicate true', () => {
    const o = filter(some(5), x => x > 3)
    return isSome(o) && o.value === 5
  })

  await test('S10b: filter — predicate false', () => {
    const o = filter(some(1), x => x > 3)
    return isNone(o)
  })

  await test('S10c: filter on none', () => {
    const o = filter(none(), () => true)
    return isNone(o)
  })

  // S11: fold (match)
  await test('S11a: fold on some', () => {
    return fold(some(42), () => 0, x => x + 1) === 43
  })

  await test('S11b: fold on none', () => {
    return fold(none(), () => 0, (x: number) => x + 1) === 0
  })

  // S12: toNullable
  await test('S12a: toNullable on some', () => {
    return toNullable(some(42)) === 42
  })

  await test('S12b: toNullable on none', () => {
    return toNullable(none()) === null
  })

  // S13: chaining
  await test('S13a: chaining some', () => {
    const o = map(map(some(5), x => x + 1), x => x * 2)
    return unwrapOr(o, 0) === 12
  })

  await test('S13b: chaining none', () => {
    const o = map(map(none() as any, (x: number) => x + 1), (x: number) => x * 2)
    return unwrapOr(o, 0) === 0
  })

  // S14: none equality (singleton)
  await test('S14: none is singleton', () => {
    return none() === none()
  })

  // S15: unwrap
  await test('S15a: unwrap on some', () => {
    return unwrap(some(42)) === 42
  })

  await test('S15b: unwrap on none — throws', () => {
    try {
      unwrap(none())
      return false
    } catch (e) {
      return e instanceof Error
    }
  })

  // S16: equals
  await test('S16a: equals — some vs some same', () => {
    return equals(some(42), some(42)) === true
  })

  await test('S16b: equals — some vs some different', () => {
    return equals(some(42), some(43)) === false
  })

  await test('S16c: equals — none vs none', () => {
    return equals(none(), none()) === true
  })

  await test('S16d: equals — some vs none', () => {
    return equals(some(42), none()) === false
  })

  await test('S16e: equals — custom eq fn', () => {
    return equals(some({ a: 1 }), some({ a: 1 }), (a, b) => a.a === b.a) === true
  })

  // S17: fromNullable with empty string (falsy but valid)
  await test('S17: fromNullable with empty string', () => {
    const o = fromNullable('')
    return isSome(o) && o.value === ''
  })

  // Laws proved in Lean (option section of proofs/lean/Uncode/Level2.lean); this code is tested against them
  const samples = [some(5), some(0), some(-3), none()] as Array<ReturnType<typeof some<number>> | ReturnType<typeof none>>
  const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
  const half = (x: number) => (x % 2 === 0 ? some(x / 2) : none())
  const pos = (x: number) => (x > 0 ? some(x) : none())

  await test('law: map with identity changes nothing; two maps are one', () =>
    samples.every(o => same(map(o, x => x), o) && same(map(map(o, x => x + 1), x => x * 2), map(o, x => (x + 1) * 2))))

  await test('law: the monad laws for flatMap', () =>
    samples.every(o => same(flatMap(o, some), o)
      && same(flatMap(flatMap(o, half), pos), flatMap(o, x => flatMap(half(x), pos)))
      && same(map(o, x => x + 1), flatMap(o, x => some(x + 1))))
    && [4, 3, 0].every(x => same(flatMap(some(x), half), half(x))))

  await test('law: nothing stays nothing and no function is called', () => {
    let calls = 0
    const n = none() as ReturnType<typeof some<number>> | ReturnType<typeof none>
    const out = [map(n, x => { calls++; return x }), flatMap(n, x => { calls++; return some(x) }), filter(n, () => { calls++; return true })]
    return calls === 0 && out.every(isNone) && unwrapOr(n, 7) === 7
  })

  await test('law: the filter laws', () =>
    samples.every(o => same(filter(o, () => true), o) && isNone(filter(o, () => false))
      && same(filter(filter(o, x => x > -1), x => x > -1), filter(o, x => x > -1))
      && same(filter(filter(o, x => x > -1), x => x < 3), filter(o, x => x > -1 && x < 3))))

  await test('law: fold picks the case and loses nothing', () =>
    samples.every(o => same(fold(o, (): ReturnType<typeof some<number>> | ReturnType<typeof none> => none(), x => some(x)), o) && isSome(o) !== isNone(o)))

  await test('law: left identity needs null to be a value (scenario S9 was wrong)', () => {
    const f = (v: number | null) => some(v === null ? 'was null' : 'was a number')
    return same(flatMap(some(null as number | null), f), f(null)) && isSome(some(null)) && isSome(some(undefined))
  })

  await test('law: a nullable value survives the round trip; a wrapped null comes back as nothing', () =>
    [1, 0, '', null].every(v => toNullable(fromNullable(v)) === v) && isNone(fromNullable(toNullable(some(null)))))

  await test('rule: an option always equals itself, also holding NaN', () => {
    const n = some(NaN)
    return equals(n, n) && equals(none(), none()) && !equals(some(1) as any, none() as any) && !equals(some(1), some(NaN))
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`option: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
