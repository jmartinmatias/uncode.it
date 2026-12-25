import { batch, batchBy, take, batchProcessor, BatchOverflowError } from './index'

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
  // ── Pure batch function ──

  // S1: batch splits array into chunks
  await test('S1: batch splits into chunks', () => {
    const result = batch([1, 2, 3, 4, 5], 2)
    return result.length === 3
      && arrEq(result[0], [1, 2])
      && arrEq(result[1], [3, 4])
      && arrEq(result[2], [5])
  })

  // S2: batch with even division
  await test('S2: batch even division', () => {
    const result = batch([1, 2, 3, 4], 2)
    return result.length === 2 && arrEq(result[0], [1, 2]) && arrEq(result[1], [3, 4])
  })

  // S3: batch empty array
  await test('S3: batch empty array', () => {
    const result = batch([], 5)
    return result.length === 0
  })

  // S4: batch size larger than array
  await test('S4: batch size larger than array', () => {
    const result = batch([1, 2], 10)
    return result.length === 1 && arrEq(result[0], [1, 2])
  })

  // S5: batch size of 1
  await test('S5: batch size of 1', () => {
    const result = batch([1, 2, 3], 1)
    return result.length === 3 && arrEq(result[0], [1]) && arrEq(result[1], [2]) && arrEq(result[2], [3])
  })

  // S6: batch with zero size throws
  await test('S6: batch zero size throws', () => {
    try { batch([1], 0); return false } catch (e) { return (e as Error).message === 'batchSize must be positive' }
  })

  // S7: batch with negative size throws
  await test('S7: batch negative size throws', () => {
    try { batch([1], -1); return false } catch (e) { return (e as Error).message === 'batchSize must be positive' }
  })

  // ── take ──

  // S8: take first n items
  await test('S8: take first n', () => {
    return arrEq(take([1, 2, 3, 4, 5], 3), [1, 2, 3])
  })

  // S9: take more than available
  await test('S9: take more than available', () => {
    return arrEq(take([1, 2], 10), [1, 2])
  })

  // S10: take 0
  await test('S10: take 0', () => {
    return arrEq(take([1, 2, 3], 0), [])
  })

  // S11: take from empty
  await test('S11: take from empty', () => {
    return arrEq(take([], 5), [])
  })

  // ── batchBy ──

  // S12: batchBy processes chunks sequentially
  await test('S12: batchBy processes chunks', async () => {
    const results = await batchBy([1, 2, 3, 4, 5], 2, (chunk) => chunk.map(x => x * 2))
    return results.length === 3
      && arrEq(results[0], [2, 4])
      && arrEq(results[1], [6, 8])
      && arrEq(results[2], [10])
  })

  // S13: batchBy with async process function
  await test('S13: batchBy async process', async () => {
    const results = await batchBy([10, 20, 30], 2, async (chunk) => chunk.reduce((a, b) => a + b, 0))
    return arrEq(results, [30, 30])
  })

  // S14: batchBy empty array
  await test('S14: batchBy empty', async () => {
    const results = await batchBy([], 5, (chunk) => chunk)
    return results.length === 0
  })

  // S15: batchBy sequential order
  await test('S15: batchBy sequential order', async () => {
    const order: number[] = []
    await batchBy([1, 2, 3], 1, async (chunk) => { order.push(chunk[0]); return chunk[0] })
    return arrEq(order, [1, 2, 3])
  })

  // ── batchProcessor (stateful) ──

  // S16: batchProcessor auto-flushes at batch size
  await test('S16: auto-flush at batch size', async () => {
    const batches: number[][] = []
    const bp = batchProcessor<number, unknown>({
      size: 3,
      process: (items) => { batches.push([...items]); return items.length },
    })
    bp.add(1); bp.add(2); bp.add(3) // triggers flush
    // Give async flush a tick
    await new Promise(r => setTimeout(r, 10))
    await bp.close()
    return batches.length >= 1 && arrEq(batches[0], [1, 2, 3])
  })

  // S17: pending reports buffered count
  await test('S17: pending reports count', async () => {
    const bp = batchProcessor({ size: 10, process: (items) => items.length })
    bp.add(1); bp.add(2)
    const count = bp.pending()
    await bp.close()
    return count === 2
  })

  // S18: manual flush processes current buffer
  await test('S18: manual flush', async () => {
    let processed: number[] = []
    const bp = batchProcessor<number, unknown>({
      size: 100,
      process: (items) => { processed = [...items]; return items.length },
    })
    bp.add(1); bp.add(2)
    await bp.flush()
    await bp.close()
    return arrEq(processed, [1, 2])
  })

  // S19: flush on empty returns undefined
  await test('S19: flush empty returns undefined', async () => {
    const bp = batchProcessor({ size: 10, process: () => 'result' })
    const result = await bp.flush()
    await bp.close()
    return result === undefined
  })

  // S20: close flushes remaining items
  await test('S20: close flushes remaining', async () => {
    let flushed: number[] = []
    const bp = batchProcessor<number, unknown>({
      size: 100,
      process: (items) => { flushed = [...items]; return items.length },
    })
    bp.add(1); bp.add(2)
    await bp.close()
    return arrEq(flushed, [1, 2])
  })

  // S21: add after close throws
  await test('S21: add after close throws', async () => {
    const bp = batchProcessor({ size: 10, process: () => null })
    await bp.close()
    try { bp.add(1); return false } catch (e) { return (e as Error).message === 'BatchProcessor is closed' }
  })

  // S22: overflow 'error' throws BatchOverflowError
  await test('S22: overflow error strategy', async () => {
    const bp = batchProcessor({ size: 100, maxBuffer: 2, overflow: 'error', process: () => null })
    bp.add(1); bp.add(2)
    try { bp.add(3); await bp.close(); return false }
    catch (e) { await bp.close(); return e instanceof BatchOverflowError }
  })

  // S23: overflow 'drop-newest' silently drops
  await test('S23: overflow drop-newest', async () => {
    let flushed: number[] = []
    const bp = batchProcessor<number, unknown>({
      size: 100, maxBuffer: 2, overflow: 'drop-newest',
      process: (items) => { flushed = [...items]; return items.length },
    })
    bp.add(1); bp.add(2); bp.add(3) // 3 should be dropped
    await bp.close()
    return arrEq(flushed, [1, 2])
  })

  // S24: overflow 'drop-oldest' removes first item
  await test('S24: overflow drop-oldest', async () => {
    let flushed: number[] = []
    const bp = batchProcessor<number, unknown>({
      size: 100, maxBuffer: 2, overflow: 'drop-oldest',
      process: (items) => { flushed = [...items]; return items.length },
    })
    bp.add(1); bp.add(2); bp.add(3) // 1 should be dropped
    await bp.close()
    return arrEq(flushed, [2, 3])
  })

  // S25: flushInterval auto-flushes periodically
  await test('S25: flushInterval auto-flushes', async () => {
    const batches: number[][] = []
    const bp = batchProcessor<number, unknown>({
      size: 100,
      flushInterval: 30,
      process: (items) => { batches.push([...items]); return items.length },
    })
    bp.add(1); bp.add(2)
    await new Promise(r => setTimeout(r, 80))
    await bp.close()
    return batches.length >= 1 && arrEq(batches[0], [1, 2])
  })

  // S26: close on empty processor returns undefined
  await test('S26: close empty returns undefined', async () => {
    const bp = batchProcessor({ size: 10, process: () => 'result' })
    const result = await bp.close()
    return result === undefined
  })

  // S27: BatchOverflowError is proper Error
  await test('S27: BatchOverflowError class', () => {
    const e = new BatchOverflowError()
    return e.name === 'BatchOverflowError' && e.message === 'Batch buffer overflow' && e instanceof Error
  })

  // ── Rules proved in Lean (batch section of proofs/lean/Uncode/Level2.lean), about a model.
  // These tests hold this code to them; they do not prove the code.
  await test('R1: chunks join back, none empty, none too big, all but the last full, right count', () => {
    for (let length = 0; length <= 40; length++) {
      const items = Array.from({ length }, (_, i) => i)
      for (let size = 1; size <= 45; size++) {
        const cs = batch(items, size)
        if (!arrEq(cs.flat(), items)) return false
        if (cs.length !== Math.ceil(length / size)) return false
        if (cs.some((c, k) => c.length === 0 || c.length > size || (k + 1 < cs.length && c.length !== size))) return false
        if (length > 0 && length <= size && cs.length !== 1) return false
      }
    }
    return true
  })
  await test('R2: a size that is not a whole number above zero is refused, never a wrong answer', () => {
    for (const bad of [NaN, 2.5, 0.5, 0, -1, -Infinity]) {
      try { batch([1, 2, 3, 4, 5], bad); return false } catch { /* refused */ }
      try { batchProcessor({ size: bad, process: () => 0 }); return false } catch { /* refused */ }
    }
    return arrEq(batch([1, 2, 3], Infinity)[0], [1, 2, 3])
  })
  await test('R3: the work stops at the first chunk that fails; later chunks are never worked on', async () => {
    for (let failAt = 0; failAt < 5; failAt++) {
      const called: number[] = []
      let error: unknown
      try {
        await batchBy([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 2, async chunk => {
          called.push(chunk[0])
          if (called.length - 1 === failAt) throw 'boom'
          return chunk
        })
      } catch (e) { error = e }
      if (error !== 'boom' || called.length !== failAt + 1 || called[failAt] !== failAt * 2) return false
    }
    return true
  })
  await test('R4: when every chunk succeeds the results are in chunk order', async () => {
    const out = await batchBy([1, 2, 3, 4, 5], 2, async chunk => { await new Promise(r => setTimeout(r, 6 - chunk[0])); return chunk[0] })
    return arrEq(out, [1, 3, 5])
  })
  await test('R5: a failed flush nobody awaits does not end the program; onError gets the error and the items', async () => {
    const seen: unknown[] = []
    let unhandled = 0
    const count = () => { unhandled++ }
    process.on('unhandledRejection', count)
    const quiet = batchProcessor<number, number>({ size: 2, process: () => { throw new Error('boom') } })
    quiet.add(1); quiet.add(2)
    const told = batchProcessor<number, number>({
      size: 2, process: async () => { throw new Error('later') },
      onError: (e, items) => { seen.push((e as Error).message, ...items) },
    })
    told.add(7); told.add(8)
    await new Promise(r => setTimeout(r, 30))
    process.off('unhandledRejection', count)
    let own = ''
    const mine = batchProcessor<number, number>({ size: 9, process: () => { throw new Error('mine') } })
    mine.add(1)
    try { await mine.flush() } catch (e) { own = (e as Error).message }
    return unhandled === 0 && seen.length === 3 && seen[0] === 'later' && seen[1] === 7 && seen[2] === 8 && own === 'mine'
  })

  await test('an interval longer than one timer can hold does not flush every millisecond', async () => {
    for (const flushInterval of [2147483648, Infinity]) {
      const batches: number[] = []
      const bp = batchProcessor<number, void>({ size: 100, flushInterval, process: (items) => { batches.push(items.length) } })
      for (let i = 0; i < 5; i++) { bp.add(i); await new Promise((r) => setTimeout(r, 4)) }
      const early = batches.length
      await bp.close()
      if (early !== 0 || batches.join() !== '5') return false
    }
    return true
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`batch: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
