import { lens, get, set, modify, over, composeLens, prop, index } from './index'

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

type User = { name: string; age: number }
type Address = { city: string; zip: string }
type UserWithAddress = { name: string; address: Address }

async function run() {
  // S1: prop get
  await test('S1: prop get', () => {
    const nameLens = prop<User, 'name'>('name')
    return get(nameLens, { name: 'JL', age: 40 }) === 'JL'
  })

  // S2: prop set — immutable
  await test('S2: prop set — immutable', () => {
    const obj = { name: 'JL', age: 40 }
    const nameLens = prop<User, 'name'>('name')
    const obj2 = set(nameLens, obj, 'Nestor')
    return obj2.name === 'Nestor' && obj2.age === 40 && obj.name === 'JL'
  })

  // S3: modify (over)
  await test('S3: modify', () => {
    const ageLens = prop<User, 'age'>('age')
    const result = modify(ageLens, { name: 'JL', age: 40 }, x => x + 1)
    return result.name === 'JL' && result.age === 41
  })

  // S4: compose — deep get
  await test('S4: compose — deep get', () => {
    const addressLens = prop<UserWithAddress, 'address'>('address')
    const cityLens = prop<Address, 'city'>('city')
    const userCity = composeLens(addressLens, cityLens)
    return get(userCity, { name: 'JL', address: { city: 'Waremme', zip: '4300' } }) === 'Waremme'
  })

  // S5: compose — deep set
  await test('S5: compose — deep set', () => {
    const addressLens = prop<UserWithAddress, 'address'>('address')
    const cityLens = prop<Address, 'city'>('city')
    const userCity = composeLens(addressLens, cityLens)
    const obj = { name: 'JL', address: { city: 'Waremme', zip: '4300' } }
    const result = set(userCity, obj, 'Luxembourg')
    return result.address.city === 'Luxembourg' && result.address.zip === '4300' && result.name === 'JL'
  })

  // S6: index get
  await test('S6: index get', () => {
    const idx1 = index<number>(1)
    return get(idx1, [10, 20, 30]) === 20
  })

  // S7: index set
  await test('S7: index set', () => {
    const idx1 = index<number>(1)
    const arr = [10, 20, 30]
    const result = set(idx1, arr, 99)
    return result[0] === 10 && result[1] === 99 && result[2] === 30
  })

  // S8: index set — immutable (original unchanged)
  await test('S8: index set — immutable', () => {
    const idx1 = index<number>(1)
    const arr = [10, 20, 30]
    set(idx1, arr, 99)
    return arr[1] === 20
  })

  // S9: Structural sharing
  await test('S9: structural sharing', () => {
    type Obj = { a: { x: number }; b: { y: number } }
    const aLens = prop<Obj, 'a'>('a')
    const xLens = prop<{ x: number }, 'x'>('x')
    const axLens = composeLens(aLens, xLens)
    const obj: Obj = { a: { x: 1 }, b: { y: 2 } }
    const obj2 = set(axLens, obj, 99)
    return obj2.b === obj.b && obj2.a !== obj.a && obj2.a.x === 99
  })

  // S10: Custom lens
  await test('S10: custom lens — getter/setter', () => {
    type ItemBag = { items: number[] }
    const countLens = lens<ItemBag, number>(
      obj => obj.items.length,
      (obj, _val) => ({ ...obj, count: _val } as any),
    )
    const obj = { items: [1, 2, 3] }
    return get(countLens, obj) === 3
  })

  // S11: over is alias for modify
  await test('S11: over is alias for modify', () => {
    return over === modify
  })

  // S12: modify with compose
  await test('S12: modify with composed lens', () => {
    const addressLens = prop<UserWithAddress, 'address'>('address')
    const cityLens = prop<Address, 'city'>('city')
    const userCity = composeLens(addressLens, cityLens)
    const obj = { name: 'JL', address: { city: 'Waremme', zip: '4300' } }
    const result = modify(userCity, obj, c => c.toUpperCase())
    return result.address.city === 'WAREMME'
  })

  // S13: prop set preserves other fields
  await test('S13: prop set preserves other fields', () => {
    type Multi = { a: number; b: number; c: number }
    const aLens = prop<Multi, 'a'>('a')
    const obj: Multi = { a: 1, b: 2, c: 3 }
    const result = set(aLens, obj, 99)
    return result.a === 99 && result.b === 2 && result.c === 3
  })

  // S14: index out of bounds get returns undefined
  await test('S14: index out of bounds get returns undefined', () => {
    const idx5 = index<number>(5)
    return get(idx5, [10, 20, 30]) === undefined
  })

  // S15: lens with string values
  await test('S15: lens with string property', () => {
    const nameLens = prop<User, 'name'>('name')
    const obj = { name: 'Alice', age: 30 }
    const result = modify(nameLens, obj, n => n.toUpperCase())
    return result.name === 'ALICE' && result.age === 30
  })

  // S16: triple composition
  await test('S16: triple composition', () => {
    type Inner = { val: number }
    type Mid = { inner: Inner }
    type Outer = { mid: Mid }
    const midLens = prop<Outer, 'mid'>('mid')
    const innerLens = prop<Mid, 'inner'>('inner')
    const valLens = prop<Inner, 'val'>('val')
    const deepLens = composeLens(composeLens(midLens, innerLens), valLens)
    const obj: Outer = { mid: { inner: { val: 42 } } }
    return get(deepLens, obj) === 42
      && set(deepLens, obj, 99).mid.inner.val === 99
      && obj.mid.inner.val === 42
  })

  // ── Rules proved in Lean (lens section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  type P = { x: number; y: number; in: { a: number; b: number } }
  const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)
  const whole: P = { x: 1, y: 2, in: { a: 3, b: 4 } }
  const X = prop<P, 'x'>('x'), IN = prop<P, 'in'>('in'), A = prop<P['in'], 'a'>('a')
  const deep = composeLens(IN, A)
  await test('R1: the three lens laws for a field, and for a composed lens', () => {
    for (const l of [X, deep]) {
      if (get(l, set(l, whole, 9)) !== 9) return false                       // read back what was set
      if (!same(set(l, whole, get(l, whole)), whole)) return false           // setting what is there changes nothing
      if (!same(set(l, set(l, whole, 7), 9), set(l, whole, 9))) return false // the second set wins
    }
    return true
  })
  await test('R2: modify reads back, identity changes nothing, two modifies are one', () => {
    const f = (v: number) => v + 1, g = (v: number) => v * 10
    return get(deep, modify(deep, whole, f)) === f(get(deep, whole)) && same(modify(deep, whole, v => v), whole)
      && same(modify(deep, modify(deep, whole, f), g), modify(deep, whole, v => g(f(v))))
      && same(set(deep, whole, 5), modify(deep, whole, () => 5))
  })
  await test('R3: setting one field leaves the others, and the original, as they were', () => {
    const after = set(deep, whole, 99)
    return after.x === 1 && after.y === 2 && after.in.b === 4 && whole.in.a === 3 && after !== whole && after.in !== whole.in
  })
  await test('R4: composition reads through and is associative', () => {
    type Q = { p: P }
    const Pq = prop<Q, 'p'>('p'), q: Q = { p: whole }
    const left = composeLens(composeLens(Pq, IN), A), right = composeLens(Pq, composeLens(IN, A))
    return get(left, q) === 3 && get(right, q) === 3 && same(set(left, q, 8), set(right, q, 8))
  })
  await test('R5: a position inside the list: read back, same length, others untouched', () => {
    const arr = [10, 20, 30]
    for (let i = 0; i < 3; i++) {
      const out = set(index<number>(i), arr, 99)
      if (get(index<number>(i), out) !== 99 || out.length !== 3) return false
      if (out.some((v, j) => j !== i && v !== arr[j])) return false
    }
    return same(arr, [10, 20, 30])
  })
  await test('R6: outside the list a set changes nothing: no holes, no stray properties', () => {
    const arr = [1, 2]
    for (const i of [5, 2, -1, 0.5, NaN]) {
      const out = set(index<number>(i), arr, 9)
      if (out !== arr || Object.keys(out).length !== 2 || get(index<number>(i), out) !== undefined) return false
    }
    return true
  })
  await test('R7: -0 over 0 is a change and reads back as -0', () => {
    return Object.is(get(X, set(X, { ...whole, x: 0 }, -0)), -0) && Object.is(get(index<number>(0), set(index<number>(0), [0], -0)), -0)
  })
  await test('R8: the custom lens of scenario S11 breaks the first law, as proved', () => {
    type S = { items: number[]; count?: number }
    const l = lens<S, number>(s => s.items.length, (s, v) => ({ ...s, count: v }))
    return get(l, set(l, { items: [1, 2, 3] }, 10)) === 3
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`lens: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
