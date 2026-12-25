import {
  nil, cons, fromArray, toArray,
  isEmpty, head, tail, length,
  map, filter, flatMap, fold,
  append, reverse, take, drop, zip,
  equals,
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

function arrEq<T>(a: T[], b: T[]): boolean {
  return a.length === b.length && a.every((v, i) => v === b[i])
}

async function run() {
  // S1: Create and access
  await test('S1: create and access head/tail', () => {
    const l = fromArray([1, 2, 3])
    return head(l) === 1 && head(tail(l)) === 2 && head(tail(tail(l))) === 3
  })

  // S2: Empty list
  await test('S2: empty list', () => {
    return isEmpty(nil()) && !isEmpty(fromArray([1]))
  })

  // S3: head/tail on empty throws
  await test('S3a: head on empty throws', () => {
    try { head(nil()); return false } catch { return true }
  })

  await test('S3b: tail on empty throws', () => {
    try { tail(nil()); return false } catch { return true }
  })

  // S4: Length
  await test('S4: length', () => {
    return length(fromArray([1, 2, 3])) === 3 && length(nil()) === 0
  })

  // S5: cons prepends
  await test('S5: cons prepends', () => {
    const l = cons(0, fromArray([1, 2]))
    return arrEq(toArray(l), [0, 1, 2])
  })

  // S6: map
  await test('S6: map', () => {
    const l = map(fromArray([1, 2, 3]), x => x * 2)
    return arrEq(toArray(l), [2, 4, 6])
  })

  // S7: filter
  await test('S7: filter', () => {
    const l = filter(fromArray([1, 2, 3, 4]), x => x % 2 === 0)
    return arrEq(toArray(l), [2, 4])
  })

  // S8: fold (reduce)
  await test('S8: fold', () => {
    return fold(fromArray([1, 2, 3]), 0, (a, x) => a + x) === 6
  })

  // S9: append (concat)
  await test('S9: append', () => {
    const l = append(fromArray([1, 2]), fromArray([3, 4]))
    return arrEq(toArray(l), [1, 2, 3, 4])
  })

  // S10: reverse
  await test('S10: reverse', () => {
    const l = reverse(fromArray([1, 2, 3]))
    return arrEq(toArray(l), [3, 2, 1])
  })

  // S11: Immutable — cons doesn't mutate
  await test('S11: immutability — cons does not mutate original', () => {
    const a = fromArray([2, 3])
    const b = cons(1, a)
    return arrEq(toArray(a), [2, 3]) && arrEq(toArray(b), [1, 2, 3])
  })

  // S12: fromArray/toArray roundtrip
  await test('S12: fromArray/toArray roundtrip', () => {
    return arrEq(toArray(fromArray([1, 2, 3])), [1, 2, 3])
  })

  // S13: map on empty
  await test('S13: map on empty', () => {
    return isEmpty(map(nil<number>(), x => x * 2))
  })

  // S14: Nested operations
  await test('S14: nested filter + map + fold', () => {
    const result = fold(
      map(filter(fromArray([1, 2, 3, 4, 5]), x => x > 2), x => x * 10),
      0,
      (a, x) => a + x,
    )
    return result === 120
  })

  // S15: take
  await test('S15a: take', () => {
    return arrEq(toArray(take(fromArray([1, 2, 3, 4, 5]), 3)), [1, 2, 3])
  })

  await test('S15b: take more than length', () => {
    return arrEq(toArray(take(fromArray([1, 2]), 5)), [1, 2])
  })

  await test('S15c: take 0', () => {
    return isEmpty(take(fromArray([1, 2, 3]), 0))
  })

  // S16: drop
  await test('S16a: drop', () => {
    return arrEq(toArray(drop(fromArray([1, 2, 3, 4, 5]), 2)), [3, 4, 5])
  })

  await test('S16b: drop more than length', () => {
    return isEmpty(drop(fromArray([1, 2]), 5))
  })

  await test('S16c: drop 0', () => {
    return arrEq(toArray(drop(fromArray([1, 2, 3]), 0)), [1, 2, 3])
  })

  // S17: zip
  await test('S17a: zip equal length', () => {
    const l = zip(fromArray([1, 2, 3]), fromArray(['a', 'b', 'c']))
    const arr = toArray(l)
    return arr.length === 3
      && arr[0][0] === 1 && arr[0][1] === 'a'
      && arr[2][0] === 3 && arr[2][1] === 'c'
  })

  await test('S17b: zip unequal length — truncates', () => {
    const l = zip(fromArray([1, 2]), fromArray(['a', 'b', 'c']))
    return length(l) === 2
  })

  await test('S17c: zip with empty', () => {
    return isEmpty(zip(nil(), fromArray([1, 2])))
  })

  // S18: flatMap
  await test('S18: flatMap', () => {
    const l = flatMap(fromArray([1, 2, 3]), x => fromArray([x, x * 10]))
    return arrEq(toArray(l), [1, 10, 2, 20, 3, 30])
  })

  // S19: equals
  await test('S19a: equals — same lists', () => {
    return equals(fromArray([1, 2, 3]), fromArray([1, 2, 3])) === true
  })

  await test('S19b: equals — different lists', () => {
    return equals(fromArray([1, 2, 3]), fromArray([1, 2, 4])) === false
  })

  await test('S19c: equals — different lengths', () => {
    return equals(fromArray([1, 2]), fromArray([1, 2, 3])) === false
  })

  await test('S19d: equals — both empty', () => {
    return equals(nil(), nil()) === true
  })

  await test('S19e: equals — custom eq fn', () => {
    return equals(
      fromArray([{ a: 1 }, { a: 2 }]),
      fromArray([{ a: 1 }, { a: 2 }]),
      (a, b) => a.a === b.a,
    ) === true
  })

  // S20: empty list roundtrip
  await test('S20: empty list roundtrip', () => {
    return arrEq(toArray(fromArray([])), []) && isEmpty(fromArray([]))
  })

  // S21: reverse empty
  await test('S21: reverse empty', () => {
    return isEmpty(reverse(nil()))
  })

  // S22: append with empty
  await test('S22a: append empty + list', () => {
    return arrEq(toArray(append(nil(), fromArray([1, 2]))), [1, 2])
  })

  await test('S22b: append list + empty', () => {
    return arrEq(toArray(append(fromArray([1, 2]), nil())), [1, 2])
  })

  // ── Rules proved in Lean (list section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  const L = (n: number, from = 0) => fromArray(Array.from({ length: n }, (_, i) => from + i))
  const sameArr = (a: unknown[], b: unknown[]) => JSON.stringify(a) === JSON.stringify(b)
  await test('R1: cons, head, tail and length fit together; empty means length zero', () => {
    for (let n = 0; n <= 6; n++) {
      const l = L(n), c = cons(99, l)
      if (head(c) !== 99 || !equals(tail(c), l) || length(c) !== n + 1) return false
      if (isEmpty(l) !== (length(l) === 0)) return false
      if (n > 0 && !equals(cons(head(l), tail(l)), l)) return false
    }
    return true
  })
  await test('R2: map laws, and the sizes of map and filter', () => {
    const f = (x: number) => x + 1, g = (x: number) => x * 3
    for (let n = 0; n <= 6; n++) {
      const l = L(n)
      if (!equals(map(map(l, f), g), map(l, x => g(f(x)))) || !equals(map(l, x => x), l)) return false
      if (length(map(l, f)) !== n || length(filter(l, x => x % 2 === 0)) > n) return false
    }
    return true
  })
  await test('R3: append: empty on either side, associative, lengths add, both kept whole', () => {
    for (let a = 0; a <= 4; a++) for (let b = 0; b <= 4; b++) for (let c = 0; c <= 3; c++) {
      const x = L(a), y = L(b, 10), z = L(c, 20)
      if (!equals(append(append(x, y), z), append(x, append(y, z)))) return false
      if (length(append(x, y)) !== a + b) return false
      if (!sameArr(toArray(append(x, y)), [...toArray(x), ...toArray(y)])) return false
    }
    return equals(append(L(3), nil()), L(3)) && equals(append(nil(), L(3)), L(3))
  })
  await test('R4: reverse twice is the list; reverse of an append; fold of an append; fold left and right', () => {
    const f = (acc: string, x: number) => acc + x
    for (let a = 0; a <= 5; a++) for (let b = 0; b <= 5; b++) {
      const x = L(a), y = L(b, 10)
      if (!equals(reverse(reverse(x)), x) || length(reverse(x)) !== a) return false
      if (!equals(reverse(append(x, y)), append(reverse(y), reverse(x)))) return false
      if (fold(append(x, y), '', f) !== fold(y, fold(x, '', f), f)) return false
      if (fold(x, '', f) !== toArray(reverse(x)).reduceRight(f, '')) return false
      if (fold(x, 0, n => n + 1) !== a) return false
    }
    return true
  })
  await test('R5: equals: different lengths never; a list equals itself, also with NaN and with lists inside', () => {
    const nested = () => fromArray([fromArray([1, 2]), fromArray([3])])
    return !equals(L(2), L(3)) && !equals(L(3), L(2)) && equals(fromArray([1, NaN]), fromArray([1, NaN]))
      && equals(nested(), nested()) && !equals(nested(), fromArray([fromArray([1, 2]), fromArray([4])]))
      && !equals(fromArray([NaN]), fromArray([NaN]), (a, b) => a === b)
  })
  await test('R6: a list cannot be written into', () => {
    const l = L(3)
    try { (l as unknown as { head: number }).head = 99 } catch { /* refused */ }
    try { (l as unknown as { tail: unknown }).tail = nil() } catch { /* refused */ }
    return sameArr(toArray(l), [0, 1, 2])
  })
  await test('R7: a count that is not a whole number never gives more than asked', () => {
    return sameArr(toArray(take(L(4), 2.5)), [0, 1]) && sameArr(toArray(drop(L(4), 2.5)), [2, 3])
      && sameArr(toArray(take(L(4), NaN)), []) && sameArr(toArray(drop(L(4), -1)), [0, 1, 2, 3])
      && sameArr([...toArray(take(L(5), 2)), ...toArray(drop(L(5), 2))], toArray(L(5)))
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`list: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
