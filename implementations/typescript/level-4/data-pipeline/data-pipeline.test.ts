/**
 * Test suite for data-pipeline -- Level 4
 */

import {
  dataPipeline,
  type DataPipelineConfig,
  type ErrorPolicy,
} from './data-pipeline'

// ---- Custom test runner --------------------------------------------------

let passed = 0
let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`  PASS: ${name}`) }
    else    { failed++; console.log(`  FAIL: ${name}`) }
  } catch (e) {
    failed++; console.log(`  FAIL: ${name} -- threw: ${e}`)
  }
}

// ---- Tests ---------------------------------------------------------------

async function run() {
  console.log('data-pipeline -- Level 4 tests\n')

  // -- Basic ETL --

  await test('basic extract-transform-load', async () => {
    const loaded: unknown[][] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) {
              extracted = true
              return [1, 2, 3]
            }
            return []
          },
        },
      },
      stages: [
        { name: 'double', transform: (r: unknown) => (r as number) * 2 },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 3 && loaded[0][0] === 2 && loaded[1][0] === 4 && loaded[2][0] === 6
  })

  await test('multiple stages in sequence', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [5] }
            return []
          },
        },
      },
      stages: [
        { name: 'add10', transform: (r: unknown) => (r as number) + 10 },
        { name: 'double', transform: (r: unknown) => (r as number) * 2 },
        { name: 'toString', transform: (r: unknown) => `val:${r}` },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 1 && loaded[0] === 'val:30'
  })

  // -- Filtering --

  await test('stage can filter records by returning null', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2, 3, 4, 5] }
            return []
          },
        },
      },
      stages: [
        { name: 'evens-only', transform: (r: unknown) => (r as number) % 2 === 0 ? r : null },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 2 && loaded[0] === 2 && loaded[1] === 4
  })

  // -- Error policies --

  await test('skip error policy continues on failure', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2, 3] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'fail-on-2',
          transform: (r: unknown) => {
            if ((r as number) === 2) throw new Error('bad record')
            return r
          },
        },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    const s = dp.status()
    return loaded.length === 2 && s.failed === 1
  })

  await test('stop error policy halts on first failure', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2, 3] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'fail-on-2',
          transform: (r: unknown) => {
            if ((r as number) === 2) throw new Error('stop here')
            return r
          },
        },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'stop',
    })

    await dp.start()
    return loaded.length === 1 && loaded[0] === 1
  })

  await test('dead-letter error policy records failed items', async () => {
    const loaded: unknown[] = []
    const failedRecords: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2, 3] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'fail-on-2',
          transform: (r: unknown) => {
            if ((r as number) === 2) throw new Error('bad')
            return r
          },
        },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'dead-letter',
    })

    dp.on('record:failed', ({ record }) => failedRecords.push(record))
    await dp.start()
    return loaded.length === 2 && failedRecords.length === 1
  })

  // -- Deduplication --

  await test('deduplication skips duplicate records', async () => {
    const loaded: unknown[] = []
    let batch = 0

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            batch++
            if (batch === 1) return [{ id: 'a', val: 1 }, { id: 'b', val: 2 }]
            if (batch === 2) return [{ id: 'a', val: 1 }, { id: 'c', val: 3 }] // 'a' is duplicate
            return []
          },
        },
      },
      stages: [
        { name: 'passthrough', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
      dedupKey: (r) => (r as { id: string }).id,
    })

    await dp.start()
    return loaded.length === 3 // a, b, c (a not duplicated)
  })

  // -- Validation --

  await test('stage validation rejects invalid records', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [10, -5, 20, -1] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'positive-only',
          transform: (r: unknown) => r,
          validate: (r: unknown) => (r as number) > 0,
        },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 2 && dp.status().failed === 2
  })

  // -- Multiple sources --

  await test('multiple sources are all extracted', async () => {
    const loaded: unknown[] = []
    let sAExtracted = false
    let sBExtracted = false

    const dp = dataPipeline({
      sources: {
        sourceA: {
          extract: () => {
            if (!sAExtracted) { sAExtracted = true; return ['a1', 'a2'] }
            return []
          },
        },
        sourceB: {
          extract: () => {
            if (!sBExtracted) { sBExtracted = true; return ['b1'] }
            return []
          },
        },
      },
      stages: [
        { name: 'pass', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 3
  })

  // -- Multiple destinations --

  await test('records go to all destinations', async () => {
    const dest1: unknown[] = []
    const dest2: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [42] }
            return []
          },
        },
      },
      stages: [
        { name: 'pass', transform: (r: unknown) => r },
      ],
      destinations: {
        first: { load: (records) => { dest1.push(...records) }, batchSize: 1 },
        second: { load: (records) => { dest2.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return dest1.length === 1 && dest1[0] === 42 && dest2.length === 1 && dest2[0] === 42
  })

  // -- Status --

  await test('status reports processed and failed counts', async () => {
    let extracted = false
    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2, 3, 4, 5] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'sometimes-fail',
          transform: (r: unknown) => {
            if ((r as number) % 2 === 0) throw new Error('even')
            return r
          },
        },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    const s = dp.status()
    return s.processed === 3 && s.failed === 2 && s.running === false
  })

  await test('status includes per-stage metrics', async () => {
    let extracted = false
    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2] }
            return []
          },
        },
      },
      stages: [
        { name: 'stage-one', transform: (r: unknown) => r },
        { name: 'stage-two', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    const s = dp.status()
    return (
      s.stageMetrics['stage-one'] !== undefined &&
      s.stageMetrics['stage-one'].processed === 2 &&
      s.stageMetrics['stage-two'] !== undefined &&
      s.stageMetrics['stage-two'].processed === 2
    )
  })

  // -- Events --

  await test('emits record:processed event', async () => {
    const events: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1] }
            return []
          },
        },
      },
      stages: [
        { name: 's1', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    dp.on('record:processed', e => events.push(e))
    await dp.start()
    return events.length >= 1
  })

  await test('emits record:failed event on error', async () => {
    const events: { record: unknown; stage: string; error: unknown }[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1] }
            return []
          },
        },
      },
      stages: [
        { name: 'boom', transform: () => { throw new Error('kaboom') } },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    dp.on('record:failed', e => events.push(e))
    await dp.start()
    return events.length === 1 && events[0].stage === 'boom'
  })

  await test('emits pipeline:complete event', async () => {
    let completed = false
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1] }
            return []
          },
        },
      },
      stages: [
        { name: 'p', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    dp.on('pipeline:complete', () => { completed = true })
    await dp.start()
    return completed
  })

  // -- Source lifecycle --

  await test('source setup and teardown are called', async () => {
    let setupCalled = false
    let teardownCalled = false
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1] }
            return []
          },
          setup: () => { setupCalled = true },
          teardown: () => { teardownCalled = true },
        },
      },
      stages: [
        { name: 'p', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return setupCalled && teardownCalled
  })

  // -- maxRecords --

  await test('maxRecords limits total processed records', async () => {
    let callCount = 0

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            callCount++
            if (callCount <= 10) return [callCount]
            return []
          },
        },
      },
      stages: [
        { name: 'p', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
      maxRecords: 3,
    })

    await dp.start()
    return dp.status().processed === 3
  })

  // -- Empty source --

  await test('handles empty source gracefully', async () => {
    const dp = dataPipeline({
      sources: {
        main: { extract: () => [] },
      },
      stages: [
        { name: 'p', transform: (r: unknown) => r },
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return dp.status().processed === 0 && dp.status().failed === 0
  })

  // -- Async transforms --

  await test('handles async transform functions', async () => {
    const loaded: unknown[] = []
    let extracted = false

    const dp = dataPipeline({
      sources: {
        main: {
          extract: () => {
            if (!extracted) { extracted = true; return [1, 2] }
            return []
          },
        },
      },
      stages: [
        {
          name: 'async-double',
          transform: async (r: unknown) => {
            await new Promise(resolve => setTimeout(resolve, 5))
            return (r as number) * 2
          },
        },
      ],
      destinations: {
        out: { load: (records) => { loaded.push(...records) }, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    await dp.start()
    return loaded.length === 2 && loaded[0] === 2 && loaded[1] === 4
  })

  // -- Stop --

  await test('stop prevents further processing', async () => {
    let count = 0

    const dp = dataPipeline({
      sources: {
        main: {
          extract: async () => {
            count++
            await new Promise(resolve => setTimeout(resolve, 10))
            return [count]
          },
        },
      },
      stages: [
        { name: 'slow', transform: async (r: unknown) => {
          await new Promise(resolve => setTimeout(resolve, 20))
          return r
        }},
      ],
      destinations: {
        out: { load: () => {}, batchSize: 1 },
      },
      errorPolicy: 'skip',
    })

    // Start in background, stop quickly
    const startPromise = dp.start()
    await new Promise(resolve => setTimeout(resolve, 50))
    await dp.stop()
    await startPromise
    return dp.status().running === false
  })

  // -- Found while writing the data pipeline's rules (29 Nov 2026) --

  const once = (xs: unknown[]) => { let done = false; return { extract: () => { if (done) return []; done = true; return xs } } }

  await test('a record filtered out by one stage reaches no later stage', async () => {
    const seen: unknown[] = [], loaded: unknown[] = []
    const dp = dataPipeline({ sources: { s: once([1, 2]) }, errorPolicy: 'skip', destinations: { d: { load: (rs) => { loaded.push(...rs) } } },
      stages: [{ name: 'a', transform: (r: any) => (r === 1 ? null : r) }, { name: 'b', transform: (r: any) => { seen.push(r); return r } }] })
    await dp.start()
    return JSON.stringify(seen) === '[2]' && JSON.stringify(loaded) === '[2]'
  })

  await test('a failed load is a failure, handled by the error policy', async () => {
    const dp = dataPipeline({ sources: { s: once([1, 2]) }, errorPolicy: 'stop', destinations: { d: { load: () => { throw new Error('disk') } } },
      stages: [{ name: 'a', transform: (r: any) => r }] })
    await dp.start()
    const s = dp.status()
    return s.processed === 0 && s.failed === 1
  })

  await test('a batch source with deduplication ends', async () => {
    const dp = dataPipeline({ sources: { s: { extract: () => [1, 2] } }, errorPolicy: 'skip', destinations: { d: { load: () => {} } },
      stages: [{ name: 'a', transform: (r: any) => r }], dedupKey: (r) => String(r) })
    const ended = await Promise.race([dp.start().then(() => true), new Promise<boolean>((r) => setTimeout(() => r(false), 1000))])
    if (!ended) await dp.stop()
    return ended && dp.status().processed === 2
  })

  // -- Summary --
  // Added 25 Dec 2026, each failing on the code before.
  const within = <T>(p: Promise<T>, ms = 5000): Promise<T | 'waits for ever'> =>
    Promise.race([p, new Promise<'waits for ever'>((r) => setTimeout(() => r('waits for ever'), ms).unref())])

  await test('no record goes in twice, however many there are', async () => {
    const all = Array.from({ length: 10_001 }, (_, i) => i)
    let loaded = 0
    const dp = dataPipeline({
      sources: { main: { extract: () => all } },  // the whole batch on every call
      stages: [], errorPolicy: 'skip', dedupKey: (r: unknown) => String(r),
      destinations: { out: { load: () => { if (++loaded > 25_000) void dp.stop() } } },
    })
    await dp.start()
    return loaded === 10_001
  })

  await test('dedupSize bounds what is remembered', async () => {
    const loaded: unknown[] = []
    let batch: number[] | null = [1, 2, 3, 1, 3]
    const dp = dataPipeline({
      sources: { main: { extract: () => { const b = batch ?? []; batch = null; return b } } },
      stages: [], errorPolicy: 'skip', dedupKey: (r: unknown) => String(r), dedupSize: 2,
      destinations: { out: { load: (rs) => { loaded.push(...rs) } } },
    })
    await dp.start()
    return loaded.join() === '1,2,3,1'
  })

  await test('a dedupKey that throws is a failure of that record', async () => {
    const loaded: unknown[] = []
    let rounds = 0
    const dp = dataPipeline({
      // the whole batch on every call; the run ends by itself, with one failure told (100: a run that does not)
      sources: { main: { extract: () => ++rounds > 100 ? [] : [{ id: 1 }, null, { id: 2 }] } },
      stages: [], errorPolicy: 'dead-letter', dedupKey: (r: unknown) => String((r as { id: number }).id),
      destinations: { out: { load: (rs) => { loaded.push(...rs) } } },
    })
    await dp.start()
    return loaded.length === 2 && dp.status().failed === 1 && !dp.status().running && rounds === 2
      && dp.deadLetters()[0].stage === 'dedupKey'
  })

  await test('a setup that fails leaves the pipeline able to start again', async () => {
    let up = false, tornDown = 0
    const loaded: unknown[] = []
    let batch: number[] | null = [1]
    const dp = dataPipeline({
      sources: {
        first: { extract: () => [], teardown: () => { tornDown++ } },
        main: { setup: () => { if (!up) throw new Error('no db') }, extract: () => { const b = batch ?? []; batch = null; return b } },
      },
      stages: [], errorPolicy: 'skip', destinations: { out: { load: (rs) => { loaded.push(...rs) } } },
    })
    const refused = await dp.start().then(() => false, (e) => (e as Error).message === 'no db')
    const running = dp.status().running
    const torn = tornDown
    up = true
    await dp.stop()
    await dp.start()
    return refused && !running && torn === 1 && loaded.join() === '1'
  })

  await test('a source that fails is told as a stage:error', async () => {
    const told: string[] = []
    const dp = dataPipeline({
      sources: { main: { extract: () => { throw new Error('no db') } } },
      stages: [], errorPolicy: 'skip', destinations: {},
    })
    dp.on('stage:error', (e) => { told.push(e.stage) })
    await dp.start()
    return told.join() === 'extract:main'
  })

  await test('a replay during a run is refused, and stop waits for a replay', async () => {
    const loaded: unknown[] = []
    let batch: number[] | null = [1, 2, 3]
    let go: () => void = () => {}
    let gate = new Promise<void>((r) => { go = r })
    const dp = dataPipeline({
      sources: { main: { extract: () => { const b = batch ?? []; batch = null; return b } } },
      stages: [{ name: 'wait', transform: async (r: unknown) => { await gate; return r } }],
      errorPolicy: 'skip', destinations: { out: { load: (rs) => { loaded.push(...rs) } } },
    })
    const run = dp.start()
    const refused = await within(dp.replay(0, 1).then(() => false, () => true), 200)
    go(); await run
    const all = loaded.join()
    batch = [4]; gate = new Promise<void>((r) => { go = r })
    const replay = dp.replay(0, 1)
    await new Promise((r) => setImmediate(r))
    let stopped = false
    const stop = dp.stop().then(() => { stopped = true })
    await new Promise((r) => setTimeout(r, 5))
    const early = stopped
    go(); await replay; await stop
    return refused === true && all === '1,2,3' && !early && loaded.join() === '1,2,3,4'
  })

  await test('each stage counts and times its own records', async () => {
    let batch: number[] | null = [1, 2, 3]
    const dp = dataPipeline({
      sources: { main: { extract: () => { const b = batch ?? []; batch = null; return b } } },
      stages: [
        { name: 'first', transform: async (r: unknown) => { await new Promise((x) => setTimeout(x, 15)); return r === 1 ? null : r } },
        { name: 'second', transform: (r: unknown) => { if (r === 2) throw new Error('bad'); return r } },
      ],
      errorPolicy: 'skip', destinations: {},
    })
    await dp.start()
    const { first, second } = dp.status().stageMetrics
    return first.processed === 3 && first.failed === 0 && first.avgMs >= 10 && second.processed === 1 && second.failed === 1
  })

  // Decision 12, 30 Nov 2026: replay(from, to) takes positions in what the sources hand out.
  await test('replay(from, to) takes positions in the sources\' output', async () => {
    const loaded: unknown[] = []
    let batch: string[] | null = null
    const dp = dataPipeline({
      sources: { main: { extract: () => { const b = batch ?? []; batch = null; return b } } },
      stages: [{ name: 'same', transform: (r: unknown) => r }],
      destinations: { out: { load: (rs) => { loaded.push(...rs) }, batchSize: 1 } },
      errorPolicy: 'skip',
      dedupKey: (r: unknown) => String(r),
    })
    batch = ['a', 'b', 'c', 'd', 'e']; await dp.start()
    batch = ['a', 'b', 'c', 'd', 'e']; await dp.replay(1, 3)
    return loaded.join('') === 'abcdebc'
  })

  // replay had no test until 29 Nov 2026; it then turned out to forget what deduplication had seen.
  await test('replay reprocesses, and deduplication still holds afterwards', async () => {
    const loaded: unknown[] = []
    let batch: number[] | null = null
    const dp = dataPipeline({
      sources: { main: { extract: () => { const b = batch ?? []; batch = null; return b } } },
      stages: [{ name: 'same', transform: (r: unknown) => r }],
      destinations: { out: { load: (rs) => { loaded.push(...rs) }, batchSize: 1 } },
      errorPolicy: 'skip',
      dedupKey: (r: unknown) => String(r),
    })
    batch = [1, 2]; await dp.start()
    const first = loaded.join()
    batch = [3]; await dp.replay(0, Date.now())  // the replay sees only 3
    const replayed = loaded.join()
    batch = [1, 2, 3]; await dp.start()  // all three were seen before: nothing new
    return first === '1,2' && replayed === '1,2,3' && loaded.join() === '1,2,3'
  })

  console.log(`\n${passed} passed, ${failed} failed, ${passed + failed} total`)
  if (failed > 0) process.exit(1)
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 }).catch(e => { console.error(e); process.exit(1) })
