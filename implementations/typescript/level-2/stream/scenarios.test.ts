import { stream, repeat, fromIterable, fromGenerator, merge, take } from './index'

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
  return a.length === b.length && a.every((v, i) => {
    if (Array.isArray(v) && Array.isArray(b[i])) return arrEq(v as any, b[i] as any)
    return v === b[i]
  })
}

async function run() {
  // S1: stream generates infinite sequence — take first 5 naturals
  await test('S1: infinite stream with take', () => {
    const s = stream(0, n => n + 1)
    return arrEq(s.take(5), [0, 1, 2, 3, 4])
  })

  // S2: standalone take function
  await test('S2: standalone take function', () => {
    const s = stream(1, n => n + 1)
    return arrEq(take(s, 3), [1, 2, 3])
  })

  // S3: map transforms elements lazily
  await test('S3: map transforms', () => {
    const s = stream(1, n => n + 1).map(n => n * 10)
    return arrEq(s.take(3), [10, 20, 30])
  })

  // S4: filter selects matching elements
  await test('S4: filter selects', () => {
    const s = stream(1, n => n + 1).filter(n => n % 2 === 0)
    return arrEq(s.take(4), [2, 4, 6, 8])
  })

  // S5: takeWhile stops at predicate
  await test('S5: takeWhile', () => {
    const s = stream(1, n => n + 1).takeWhile(n => n < 5)
    return arrEq(s.take(100), [1, 2, 3, 4])
  })

  // S6: skip skips first n elements
  await test('S6: skip', () => {
    const s = stream(1, n => n + 1).skip(3)
    return arrEq(s.take(3), [4, 5, 6])
  })

  // S7: repeat creates infinite stream of same value
  await test('S7: repeat', () => {
    const s = repeat('x')
    return arrEq(s.take(4), ['x', 'x', 'x', 'x'])
  })

  // S8: fromIterable creates finite stream
  await test('S8: fromIterable', () => {
    const s = fromIterable([10, 20, 30])
    return arrEq(s.take(10), [10, 20, 30])
  })

  // S9: fromIterable empty
  await test('S9: fromIterable empty', () => {
    const s = fromIterable([])
    return arrEq(s.take(5), [])
  })

  // S10: fromGenerator
  await test('S10: fromGenerator', () => {
    const s = fromGenerator(function* () { yield 'a'; yield 'b'; yield 'c' })
    return arrEq(s.take(5), ['a', 'b', 'c'])
  })

  // S11: zip combines two streams
  await test('S11: zip', () => {
    const a = stream(1, n => n + 1)
    const b = fromIterable(['a', 'b', 'c'])
    const zipped = a.zip(b)
    const result = zipped.take(3)
    return result.length === 3
      && arrEq(result[0] as any, [1, 'a'] as any)
      && arrEq(result[1] as any, [2, 'b'] as any)
      && arrEq(result[2] as any, [3, 'c'] as any)
  })

  // S12: zip stops at shorter stream
  await test('S12: zip stops at shorter', () => {
    const a = fromIterable([1, 2])
    const b = fromIterable(['x', 'y', 'z'])
    const result = a.zip(b).take(10)
    return result.length === 2
  })

  // S13: scan produces running accumulation
  await test('S13: scan running sum', () => {
    const s = stream(1, n => n + 1).scan((acc, n) => acc + n, 0)
    // yields: 0, 0+1=1, 1+2=3, 3+3=6, 6+4=10
    return arrEq(s.take(5), [0, 1, 3, 6, 10])
  })

  // S14: chained operations — filter + map + take
  await test('S14: chained filter + map + take', () => {
    const s = stream(1, n => n + 1)
      .filter(n => n % 2 === 0)
      .map(n => n * 100)
    return arrEq(s.take(3), [200, 400, 600])
  })

  // S15: merge interleaves streams
  await test('S15: merge interleaves', () => {
    const a = fromIterable([1, 2, 3])
    const b = fromIterable([10, 20, 30])
    const result = merge(a, b).take(10)
    // Round-robin: iterates from end to start of gens array, so b first then a per round
    return result.length === 6
  })

  // S16: merge with empty stream
  await test('S16: merge with empty', () => {
    const a = fromIterable([1, 2])
    const b = fromIterable<number>([])
    const result = merge(a, b).take(10)
    return arrEq(result, [1, 2])
  })

  // S17: Symbol.iterator works with for...of
  await test('S17: Symbol.iterator with for...of', () => {
    const s = fromIterable([5, 10, 15])
    const collected: number[] = []
    for (const v of s) {
      collected.push(v)
    }
    return arrEq(collected, [5, 10, 15])
  })

  // S18: take 0 returns empty
  await test('S18: take 0', () => {
    const s = stream(1, n => n + 1)
    return arrEq(s.take(0), [])
  })

  // S19: multiple take calls on same stream re-start (generators re-created)
  await test('S19: multiple take calls re-start', () => {
    const s = stream(1, n => n + 1)
    const first = s.take(3)
    const second = s.take(3)
    return arrEq(first, [1, 2, 3]) && arrEq(second, [1, 2, 3])
  })

  // S20: skip more than available returns empty from finite
  await test('S20: skip more than available', () => {
    const s = fromIterable([1, 2]).skip(10)
    return arrEq(s.take(5), [])
  })

  // S21: fibonacci via stream
  await test('S21: fibonacci via stream', () => {
    const fib = stream([0, 1] as [number, number], ([a, b]) => [b, a + b] as [number, number])
      .map(([a]) => a)
    return arrEq(fib.take(7), [0, 1, 1, 2, 3, 5, 8])
  })

  // S22: scan on empty finite stream yields just initial
  await test('S22: scan on empty', () => {
    const s = fromIterable<number>([]).scan((acc, n) => acc + n, 0)
    return arrEq(s.take(10), [0])
  })

  // ── Rules proved in Lean (stream section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  const nat = () => stream(0, x => x + 1)
  await test('R1: take gives exactly n, in order, and taking more only adds at the end', () => {
    for (let n = 0; n <= 30; n++) {
      const got = nat().take(n)
      if (got.length !== n || got.some((v, k) => v !== k)) return false
      if (!arrEq(nat().take(n + 7).slice(0, n), got)) return false
    }
    return true
  })
  await test('R2: a stream is a value: reading it twice gives the same, also from a one-shot source', () => {
    const s = nat()
    function* once() { yield 1; yield 2; yield 3 }
    const one = fromIterable(once())
    return arrEq(s.take(3), s.take(3)) && arrEq(one.take(2), [1, 2]) && arrEq(one.take(3), [1, 2, 3]) && arrEq(one.map(x => x * 2).take(5), [2, 4, 6])
  })
  await test('R3: lazy: take n calls next n - 1 times and looks no further', () => {
    for (let n = 1; n <= 10; n++) {
      let calls = 0
      stream(0, x => { calls++; if (x >= n - 1) throw new Error('looked too far'); return x + 1 }).take(n)
      if (calls !== n - 1) return false
    }
    return true
  })
  await test('R4: a count that is not a whole number never gives more than asked', () => {
    const s = nat()
    return arrEq(s.take(2.5), [0, 1]) && arrEq(s.take(NaN), []) && arrEq(s.take(-1), []) && arrEq(s.skip(2.5).take(2), [2, 3]) && arrEq(s.skip(-3).take(2), [0, 1])
  })
  await test('R5: map then take is take then map; identity and composition', () => {
    const f = (x: number) => x * 3, g = (x: number) => x + 1
    return arrEq(nat().map(f).take(9), nat().take(9).map(f)) && arrEq(nat().map(x => x).take(9), nat().take(9))
      && arrEq(nat().map(f).map(g).take(9), nat().map(x => g(f(x))).take(9))
  })
  await test('R6: skip k then take n is take k + n without the first k; skipping twice adds up', () => {
    for (let k = 0; k <= 6; k++) for (let n = 0; n <= 6; n++) {
      if (!arrEq(nat().skip(k).take(n), nat().take(k + n).slice(k))) return false
      if (!arrEq(nat().skip(k).skip(n).take(4), nat().skip(k + n).take(4))) return false
    }
    return true
  })
  await test('R7: repeat gives the value n times and is the stream that never moves', () => {
    return arrEq(repeat(7).take(4), [7, 7, 7, 7]) && arrEq(repeat(7).take(5), stream(7, x => x).take(5)) && arrEq(repeat(2).map(x => x + 1).take(3), repeat(3).take(3))
  })
  await test('R8: filter lets only matches through, in order, never more than asked', () => {
    const even = (x: number) => x % 2 === 0
    const got = nat().filter(even).take(6)
    return arrEq(got, [0, 2, 4, 6, 8, 10]) && arrEq(nat().filter(() => true).take(5), nat().take(5)) && arrEq(nat().filter(even).take(3), got.slice(0, 3))
  })
  await test('R9: zip pairs position by position', () => {
    return arrEq(nat().zip(nat().map(x => x * x)).take(4) as unknown as number[][], [[0, 0], [1, 1], [2, 4], [3, 9]])
  })
  await test('R10: take tells the source it is done, so its clean-up runs', () => {
    let closed = 0
    const src = fromGenerator(function* () { try { let i = 0; while (true) yield i++ } finally { closed++ } })
    src.take(2); src.map(x => x + 1).filter(x => x > 0).take(2)
    return closed === 2
  })
  await test('R11: zip, scan and merge pass it on: the clean-up of what they read runs too', () => {
    let closed = 0
    const src = fromGenerator(function* () { try { let i = 0; while (true) yield i++ } finally { closed++ } })
    const ended = (read: () => unknown): number => { closed = 0; read(); return closed }
    return ended(() => src.zip(src).take(2)) === 2 && ended(() => src.zip(fromIterable([1])).take(9)) === 1
      && ended(() => src.scan((a, x) => a + x, 0).take(2)) === 1 && ended(() => merge(src, repeat(1), src).take(3)) === 2
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`stream: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
