import {
  ok, err, isOk, isErr,
  unwrap, unwrapOr, unwrapErr,
  map, mapErr, flatMap, flatMapErr,
  andThen, orElse,
  fold, tryCatch, tryCatchAsync,
  all, equals,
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
  // S1: ok wraps value
  await test('S1: ok wraps value', () => {
    const r = ok(42)
    return isOk(r) && !isErr(r) && r.value === 42
  })

  // S2: err wraps error
  await test('S2: err wraps error', () => {
    const r = err('fail')
    return isErr(r) && !isOk(r) && r.error === 'fail'
  })

  // S3: map on ok
  await test('S3: map on ok', () => {
    const r = map(ok(5), x => x * 2)
    return isOk(r) && r.value === 10
  })

  // S4: map on err — fn not called
  await test('S4: map on err — fn not called', () => {
    let called = false
    const r = map(err('fail'), (_x: never) => { called = true; return _x })
    return !called && isErr(r) && r.error === 'fail'
  })

  // S5: mapErr on err
  await test('S5: mapErr on err', () => {
    const r = mapErr(err('fail'), e => e.toUpperCase())
    return isErr(r) && r.error === 'FAIL'
  })

  // S6: mapErr on ok — fn not called
  await test('S6: mapErr on ok — fn not called', () => {
    let called = false
    const r = mapErr(ok(5), (_e: never) => { called = true; return _e })
    return !called && isOk(r) && r.value === 5
  })

  // S7: flatMap on ok (positive path)
  await test('S7a: flatMap on ok — success', () => {
    const r = flatMap(ok(5), x => x > 0 ? ok(x * 2) : err('negative'))
    return isOk(r) && r.value === 10
  })

  await test('S7b: flatMap on ok — returns err', () => {
    const r = flatMap(ok(-1), x => x > 0 ? ok(x * 2) : err('negative'))
    return isErr(r) && r.error === 'negative'
  })

  await test('S7c: flatMap on err — fn not called', () => {
    let called = false
    const r = flatMap(err('fail') as any, (_x: any) => { called = true; return ok(_x) })
    return !called && isErr(r)
  })

  // S8: unwrapOr (getOrElse)
  await test('S8a: unwrapOr on ok', () => {
    return unwrapOr(ok(42), 0) === 42
  })

  await test('S8b: unwrapOr on err', () => {
    return unwrapOr(err('fail'), 0) === 0
  })

  // S9: unwrap (getOrThrow)
  await test('S9a: unwrap on ok', () => {
    return unwrap(ok(42)) === 42
  })

  await test('S9b: unwrap on err — throws', () => {
    try {
      unwrap(err('boom'))
      return false
    } catch (e) {
      return e instanceof Error && (e as Error).message.includes('boom')
    }
  })

  // S10: fold (match)
  await test('S10a: fold on ok', () => {
    return fold(ok(42), _e => 0, x => x + 1) === 43
  })

  await test('S10b: fold on err', () => {
    return fold(err('fail'), _e => -1, x => (x as number) + 1) === -1
  })

  // S11: tryCatch
  await test('S11a: tryCatch success', () => {
    const r = tryCatch(() => JSON.parse('{"a":1}'))
    return isOk(r) && r.value.a === 1
  })

  await test('S11b: tryCatch failure', () => {
    const r = tryCatch(() => JSON.parse('{invalid}'))
    return isErr(r)
  })

  // S12: tryCatchAsync
  await test('S12a: tryCatchAsync success', async () => {
    const r = await tryCatchAsync(async () => 42)
    return isOk(r) && r.value === 42
  })

  await test('S12b: tryCatchAsync failure', async () => {
    const r = await tryCatchAsync(async () => { throw new Error('async fail') })
    return isErr(r)
  })

  // S13: chaining map + flatMap
  await test('S13a: chaining success path', () => {
    const r = flatMap(map(ok(5), x => x + 1), x => x > 5 ? ok(x) : err('too small'))
    return isOk(r) && unwrapOr(r, 0) === 6
  })

  await test('S13b: chaining error path', () => {
    const r = flatMap(map(ok(3), x => x + 1), x => x > 5 ? ok(x) : err('too small'))
    return isErr(r) && unwrapOr(r, 0) === 0
  })

  // S14: err can hold any type
  await test('S14: err with object error', () => {
    const r = err({ code: 404, msg: 'not found' })
    return isErr(r) && r.error.code === 404
  })

  // S15: unwrapErr
  await test('S15a: unwrapErr on err', () => {
    return unwrapErr(err('boom')) === 'boom'
  })

  await test('S15b: unwrapErr on ok — throws', () => {
    try {
      unwrapErr(ok(42))
      return false
    } catch (e) {
      return e instanceof Error
    }
  })

  // S16: flatMapErr / orElse
  await test('S16a: flatMapErr on err — recovery', () => {
    const r = flatMapErr(err('fail'), _e => ok(99))
    return isOk(r) && r.value === 99
  })

  await test('S16b: flatMapErr on ok — passes through', () => {
    const r = flatMapErr(ok(42), _e => ok(0))
    return isOk(r) && r.value === 42
  })

  // S17: andThen alias
  await test('S17: andThen is flatMap alias', () => {
    return andThen === flatMap
  })

  // S18: orElse alias
  await test('S18: orElse is flatMapErr alias', () => {
    return orElse === flatMapErr
  })

  // S19: all combinator
  await test('S19a: all — all ok', () => {
    const r = all([ok(1), ok(2), ok(3)])
    return isOk(r) && JSON.stringify(r.value) === '[1,2,3]'
  })

  await test('S19b: all — one err', () => {
    const r = all([ok(1), err('fail'), ok(3)])
    return isErr(r) && r.error === 'fail'
  })

  await test('S19c: all — empty array', () => {
    const r = all([])
    return isOk(r) && r.value.length === 0
  })

  // S20: equals
  await test('S20a: equals — ok vs ok same', () => {
    return equals(ok(42), ok(42)) === true
  })

  await test('S20b: equals — ok vs ok different', () => {
    return equals(ok(42), ok(43)) === false
  })

  await test('S20c: equals — err vs err same', () => {
    return equals(err('x'), err('x')) === true
  })

  await test('S20d: equals — ok vs err', () => {
    return equals(ok(42) as any, err('x') as any) === false
  })

  await test('S20e: equals — custom eq fn', () => {
    return equals(ok({ a: 1 }), ok({ a: 1 }), (a, b) => a.a === b.a) === true
  })

  // S21: ok with falsy values
  await test('S21: ok with falsy values', () => {
    return isOk(ok(0)) && ok(0).value === 0
      && isOk(ok('')) && ok('').value === ''
      && isOk(ok(false)) && ok(false).value === false
      && isOk(ok(null)) && ok(null).value === null
  })

  // Laws proved in Lean (result section of proofs/lean/Uncode/Level2.lean)
  const samples = [ok(5), ok(0), ok(-3), err('boom'), err('')] as Array<ReturnType<typeof ok<number>> | ReturnType<typeof err<string>>>
  const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
  const half = (x: number) => (x % 2 === 0 ? ok(x / 2) : err('odd'))
  const pos = (x: number) => (x > 0 ? ok(x) : err('not positive'))

  await test('law: map with identity changes nothing; two maps are one', () =>
    samples.every(r => same(map(r, x => x), r) && same(map(map(r, x => x + 1), x => x * 2), map(r, x => (x + 1) * 2))))

  await test('law: the monad laws for flatMap', () =>
    samples.every(r => same(flatMap(r, ok), r)
      && same(flatMap(flatMap(r, half), pos), flatMap(r, x => flatMap(half(x), pos))))
    && [4, 3, 0].every(x => same(flatMap(ok(x), half), half(x))))

  await test('law: an error passes through untouched and nothing after it is called', () => {
    let calls = 0
    const e = err('boom') as ReturnType<typeof err<string>> | ReturnType<typeof ok<number>>
    const out = [map(e, x => { calls++; return x }), flatMap(e, x => { calls++; return ok(x) }), unwrapOr(e, 0)]
    return calls === 0 && same(out, [e, e, 0]) && map(e, x => x) === e
  })

  await test('law: mapErr and orElse mirror map and flatMap', () =>
    samples.every(r => same(mapErr(r, e => e), r)
      && same(mapErr(mapErr(r, e => e + '!'), e => e.length), mapErr(r, e => (e + '!').length))
      && same(orElse(r, err), r)
      && same(map(mapErr(r, e => e + '!'), x => x + 1), mapErr(map(r, x => x + 1), e => e + '!'))))

  await test('law: fold picks the case and loses nothing', () =>
    samples.every(r => same(fold(r, (e): ReturnType<typeof ok<number>> | ReturnType<typeof err<string>> => err(e), x => ok(x)), r)
      && isOk(r) !== isErr(r)
      && fold(r, () => 'e', () => 'v') === (isOk(r) ? 'v' : 'e')))

  await test('law: all is every value in order, or the first error', () => {
    const lists = [[], [1], [1, 2, 3]]
    const firstErr = all<number, string>([ok(1), err('a'), ok(3), err('b')])
    return lists.every(vs => same(all(vs.map(v => ok(v))), ok(vs))) && same(firstErr, err('a'))
  })

  await test('rule: a result always equals itself, also holding NaN; errors can have their own comparison', () => {
    const n = ok(NaN); const e = err(NaN)
    return equals(n, n) && equals(e, e) && !equals(ok(1) as any, err(1) as any)
      && equals(err({ code: 1 }), err({ code: 1 }), undefined, (a, b) => a.code === b.code)
      && !equals(err({ code: 1 }), err({ code: 1 }))
  })

  await test('rule: unwrap throws the original Error unchanged; any other error is carried as the cause', () => {
    const original = new TypeError('bad input')
    let thrown: unknown; let other: any
    try { unwrap(err(original)) } catch (e) { thrown = e }
    try { unwrap(err({ code: 404 })) } catch (e) { other = e }
    return thrown === original && other instanceof Error && (other.cause as { code: number }).code === 404 && other.message.includes('404')
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`result: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
