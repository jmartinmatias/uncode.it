# SCENARIOS: batch
# ⚠️ HOLDOUT

## S1: Basic batching
- const b = batch(async chunk => chunk.map(x => x * 2), 2); await b([1, 2, 3, 4, 5]) → [2, 4, 6, 8, 10]

## S2: Chunks are correct size
- let sizes = []; const b = batch(async chunk => { sizes.push(chunk.length); return chunk }, 3); await b([1, 2, 3, 4, 5]); sizes → [3, 2]

## S3: Order preserved
- const b = batch(async chunk => chunk.reverse(), 2); await b([1, 2, 3, 4]) → [2, 1, 4, 3]

## S4: Empty collection
- const b = batch(async chunk => chunk, 2); await b([]) → []

## S5: Single item
- const b = batch(async chunk => chunk.map(x => x * 2), 5); await b([42]) → [84]

## S6: Batch size larger than collection
- const b = batch(async chunk => chunk, 100); await b([1, 2, 3]) → [1, 2, 3]

## S7: Sequential by default
- let running = 0, maxConcurrent = 0; const b = batch(async chunk => { running++; maxConcurrent = Math.max(maxConcurrent, running); await delay(50); running--; return chunk }, 1); await b([1, 2, 3]); maxConcurrent → 1

## S8: Concurrent batches
- let running = 0, maxConcurrent = 0; const b = batch(async chunk => { running++; maxConcurrent = Math.max(maxConcurrent, running); await delay(50); running--; return chunk }, 1, { concurrency: 3 }); await b([1, 2, 3]); maxConcurrent → 3

## S9: Error stops remaining
- let count = 0; const b = batch(async chunk => { count++; if (count === 2) throw "fail"; return chunk }, 1); await b([1, 2, 3]) → throws "fail"; count → 2

## S10: Progress callback
- let progress = []; const b = batch(async chunk => chunk, 2, { onBatch: (i, total) => progress.push(`${i}/${total}`) }); await b([1, 2, 3, 4, 5]); progress → ["0/3", "1/3", "2/3"]

## S11: Composable in pipe
- await pipe(x => x.filter(n => n > 0), batch(async chunk => chunk.map(n => n * 2), 2))([-1, 1, 2, 3]) → [2, 4, 6]
