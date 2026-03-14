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

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`option: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

run()
