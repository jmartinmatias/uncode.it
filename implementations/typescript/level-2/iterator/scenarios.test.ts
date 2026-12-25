import { iterator, iteratorFrom, map, filter, take, drop, fold, toArray, forEach } from './index'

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

function arrEq<T>(a: T[], b: T[]): boolean {
  return a.length === b.length && a.every((v, i) => v === b[i])
}

async function run() {
  // S1: iterator from array — basic iteration
  await test('S1: iterator from array', () => {
    const it = iterator([1, 2, 3])
    return it.next() === 1 && it.next() === 2 && it.next() === 3 && !it.hasNext()
  })

  // S2: iterator from string — iterates characters
  await test('S2: iterator from string', () => {
    const it = iterator('abc')
    return arrEq(toArray(it), ['a', 'b', 'c'])
  })

  // S3: empty array — hasNext is false immediately
  await test('S3: empty array', () => {
    const it = iterator([])
    return !it.hasNext()
  })

  // S4: next on exhausted iterator throws
  await test('S4: next on exhausted throws', () => {
    const it = iterator([1])
    it.next()
    try { it.next(); return false } catch (e) { return (e as Error).message === 'Iterator exhausted' }
  })

  // S5: reset restores iterator to beginning
  await test('S5: reset restores iterator', () => {
    const it = iterator([1, 2, 3])
    toArray(it)
    it.reset()
    return arrEq(toArray(it), [1, 2, 3])
  })

  // S6: map transforms elements lazily
  await test('S6: map transforms elements', () => {
    const it = map(iterator([1, 2, 3]), x => x * 10)
    return arrEq(toArray(it), [10, 20, 30])
  })

  // S7: map is lazy — no computation until next() called
  await test('S7: map is lazy', () => {
    let count = 0
    const it = map(iterator([1, 2, 3]), x => { count++; return x * 2 })
    if (count !== 0) return false
    it.next()
    return (count as number) === 1
  })

  // S8: filter selects matching elements
  await test('S8: filter selects matching', () => {
    const it = filter(iterator([1, 2, 3, 4, 5, 6]), x => x % 2 === 0)
    return arrEq(toArray(it), [2, 4, 6])
  })

  // S9: filter with no matches — empty
  await test('S9: filter no matches', () => {
    const it = filter(iterator([1, 3, 5]), x => x % 2 === 0)
    return !it.hasNext()
  })

  // S10: take limits elements
  await test('S10: take limits elements', () => {
    const it = take(iterator([1, 2, 3, 4, 5]), 3)
    return arrEq(toArray(it), [1, 2, 3])
  })

  // S11: take more than available returns all
  await test('S11: take more than available', () => {
    const it = take(iterator([1, 2]), 10)
    return arrEq(toArray(it), [1, 2])
  })

  // S12: take 0 returns empty
  await test('S12: take 0', () => {
    const it = take(iterator([1, 2, 3]), 0)
    return !it.hasNext()
  })

  // S13: drop skips elements
  await test('S13: drop skips elements', () => {
    const it = drop(iterator([1, 2, 3, 4, 5]), 2)
    return arrEq(toArray(it), [3, 4, 5])
  })

  // S14: drop more than available returns empty
  await test('S14: drop more than available', () => {
    const it = drop(iterator([1, 2]), 10)
    return !it.hasNext()
  })

  // S15: drop 0 returns all
  await test('S15: drop 0', () => {
    const it = drop(iterator([1, 2, 3]), 0)
    return arrEq(toArray(it), [1, 2, 3])
  })

  // S16: fold reduces to single value
  await test('S16: fold reduces', () => {
    const sum = fold(iterator([1, 2, 3, 4]), 0, (acc, x) => acc + x)
    return sum === 10
  })

  // S17: fold on empty returns initial
  await test('S17: fold on empty', () => {
    const sum = fold(iterator([]), 42, (acc, x) => acc + (x as number))
    return sum === 42
  })

  // S18: toArray collects all elements
  await test('S18: toArray collects all', () => {
    return arrEq(toArray(iterator([10, 20, 30])), [10, 20, 30])
  })

  // S19: toArray on empty returns empty
  await test('S19: toArray on empty', () => {
    return arrEq(toArray(iterator([])), [])
  })

  // S20: forEach calls fn for each element
  await test('S20: forEach calls fn', () => {
    const items: number[] = []
    forEach(iterator([1, 2, 3]), x => items.push(x))
    return arrEq(items, [1, 2, 3])
  })

  // S21: chained lazy operators — filter + map + take
  await test('S21: chained filter + map + take', () => {
    const it = take(map(filter(iterator([1, 2, 3, 4, 5, 6, 7, 8, 9]), x => x % 3 === 0), x => x * 10), 2)
    return arrEq(toArray(it), [30, 60])
  })

  // S22: iteratorFrom with generator function
  await test('S22: iteratorFrom with generator', () => {
    const it = iteratorFrom(function* () { yield 10; yield 20; yield 30 })
    return arrEq(toArray(it), [10, 20, 30])
  })

  // S23: iteratorFrom reset re-creates generator
  await test('S23: iteratorFrom reset', () => {
    const it = iteratorFrom(function* () { yield 'a'; yield 'b' })
    toArray(it)
    it.reset()
    return arrEq(toArray(it), ['a', 'b'])
  })

  // S24: iteratorFrom exhausted throws
  await test('S24: iteratorFrom exhausted throws', () => {
    const it = iteratorFrom(function* () { yield 1 })
    it.next()
    try { it.next(); return false } catch (e) { return (e as Error).message === 'Iterator exhausted' }
  })

  // S25: filter with reset
  await test('S25: filter with reset', () => {
    const base = iterator([1, 2, 3, 4])
    const it = filter(base, x => x > 2)
    const first = toArray(it)
    it.reset()
    const second = toArray(it)
    return arrEq(first, [3, 4]) && arrEq(second, [3, 4])
  })

  // S26: map with reset
  await test('S26: map with reset', () => {
    const base = iterator([1, 2])
    const it = map(base, x => x * 5)
    toArray(it)
    it.reset()
    return arrEq(toArray(it), [5, 10])
  })

  // S27: single element array
  await test('S27: single element', () => {
    const it = iterator([42])
    return it.hasNext() && it.next() === 42 && !it.hasNext()
  })

  // ── Rules proved in Lean (iterator section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  const same = (a: unknown[], b: unknown[]) => JSON.stringify(a) === JSON.stringify(b)
  const upTo = (n: number) => Array.from({ length: n }, (_, i) => i)
  await test('R1: hasNext and next agree, next walks in order, and an exhausted iterator throws', () => {
    for (let n = 0; n <= 8; n++) {
      const it = iterator(upTo(n)); const seen: number[] = []
      while (it.hasNext()) seen.push(it.next())
      if (!same(seen, upTo(n))) return false
      try { it.next(); return false } catch { /* exhausted */ }
    }
    return true
  })
  await test('R2: reset brings everything back, in the middle and after the end; twice is once', () => {
    const it = iterator([1, 2, 3, 4])
    it.next(); it.next(); it.reset()
    const a = toArray(it)
    it.reset(); it.reset()
    return same(a, [1, 2, 3, 4]) && same(toArray(it), [1, 2, 3, 4])
  })
  await test('R3: take never gives more than asked; take and drop split the elements; take after drop', () => {
    for (let n = 0; n <= 7; n++) {
      const all = upTo(6)
      if (!same([...toArray(take(iterator(all), n)), ...toArray(drop(iterator(all), n))], all)) return false
      for (let m = 0; m <= 4; m++) if (!same(toArray(take(drop(iterator(all), n), m)), all.slice(n, n + m))) return false
    }
    return same(toArray(take(iterator([1, 2, 3, 4]), 2.5)), [1, 2]) && same(toArray(drop(iterator([1, 2, 3, 4]), 2.5)), [3, 4])
      && same(toArray(take(iterator([1, 2]), NaN)), []) && same(toArray(drop(iterator([1, 2]), -1)), [1, 2])
  })
  await test('R4: the corrected law 1: filter after map is map after a filter that tests the mapped value', () => {
    const f = (x: number) => x * 2, p = (x: number) => x > 2
    const left = toArray(filter(map(iterator([1, 2, 3]), f), p))
    return same(left, toArray(map(filter(iterator([1, 2, 3]), x => p(f(x))), f))) && same(left, [4, 6])
      && !same(left, toArray(map(filter(iterator([1, 2, 3]), p), f)))
  })
  await test('R5: fold sees every element once, in order', () => {
    return same(fold(iterator([3, 1, 2]), [] as number[], (acc, x) => [...acc, x]), [3, 1, 2])
  })
  await test('R6: lazy: building a filter or a generator iterator does no work', () => {
    let tested = 0, started = 0
    const src = iterator([1, 2, 3, 4])
    const f = filter(src, x => { tested++; return x > 2 })
    const g = iteratorFrom(function* () { started++; yield 1; yield 2 })
    const untouched = tested === 0 && started === 0 && same(toArray(src), [1, 2, 3, 4])
    src.reset()
    const first = f.next()
    const afterOne = tested
    return untouched && first === 3 && afterOne === 3 && same(toArray(f), [4]) && same(toArray(g), [1, 2]) && started === 1
  })
  await test('R7: filter after reset, and a filter that lets nothing through', () => {
    const f = filter(iterator([1, 2, 3, 4]), x => x % 2 === 0)
    f.next(); f.reset()
    const none = filter(iterator([1, 3]), x => x > 9)
    return same(toArray(f), [2, 4]) && none.hasNext() === false
  })
  await test('R8: a string is walked by characters, not half-characters', () => {
    return same(toArray(iterator<string>('a😀b')), ['a', '😀', 'b'])
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`iterator: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
