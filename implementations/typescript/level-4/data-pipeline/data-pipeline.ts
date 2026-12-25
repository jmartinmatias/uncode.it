/**
 * data-pipeline -- Level 4 Organ
 * End-to-end ETL processing: extract -> transform -> load with buffered queues
 * between stages, parallel workers, deduplication, and error policies.
 *
 * Composes from:
 *   L3: pipeline, queue, worker, monitor, cache
 *   L2: result, validator, emitter
 */

import { inspect } from 'node:util'
import { pipeline as createPipeline } from '../../level-3/pipeline/pipeline'
import { createCache } from '../../level-3/cache/cache'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { emitter as createEmitter, type Emitter } from '../../level-2/emitter/index'

// ---- Types ---------------------------------------------------------------

export type ErrorPolicy = 'stop' | 'skip' | 'dead-letter'

export interface SourceConfig<T = unknown> {
  /** Produce the next batch of records. Return empty array when done. */
  extract: () => T[] | Promise<T[]>
  /** Optional: called once before first extract. */
  setup?: () => void | Promise<void>
  /** Optional: called after pipeline completes or stops. */
  teardown?: () => void | Promise<void>
}

export interface StageConfig<I = unknown, O = unknown> {
  name: string
  /** Transform a single record. May filter by returning undefined/null. */
  transform: (record: I) => O | undefined | null | Promise<O | undefined | null>
  /** Optional validation before processing. */
  validate?: (record: I) => boolean
}

export interface DestinationConfig<T = unknown> {
  /** Load a batch of records to destination. */
  load: (records: T[]) => void | Promise<void>
  /** Batch size before flushing. Default 1. */
  batchSize?: number
  /** Max time (ms) to wait before flushing an incomplete batch. Default 5000. */
  flushIntervalMs?: number
}

export interface DataPipelineConfig<T = unknown> {
  sources: Record<string, SourceConfig<T>>
  stages: StageConfig[]
  destinations: Record<string, DestinationConfig>
  errorPolicy: ErrorPolicy
  /** Enable deduplication. Records with same dedup key are skipped. */
  dedupKey?: (record: unknown) => string
  /** Remember only the last n keys, for a pipeline that lives long and must not grow. A record seen
   *  longer ago is then processed again, and a source that gives a longer batch on every call never
   *  ends. Default: all of them. */
  dedupSize?: number
  /** Maximum records to process. Default unlimited. */
  maxRecords?: number
}

export interface PipelineStatus {
  running: boolean
  processed: number
  failed: number
  throughput: number   // records per second
  stageMetrics: Record<string, { processed: number; failed: number; avgMs: number }>
}

export interface DataPipelineEventMap {
  [key: string]: unknown
  'record:processed': { record: unknown; stage: string }
  'record:failed': { record: unknown; stage: string; error: unknown }
  'stage:error': { stage: string; error: unknown; record: unknown }
  'pipeline:complete': { processed: number; failed: number }
  'throughput': { recordsPerSecond: number }
}

type DataPipelineEvent = keyof DataPipelineEventMap
type Unsubscribe = () => void

export interface DataPipeline {
  /** Rejects when a source's setup fails; the pipeline is then not running. */
  start(): Promise<void>
  stop(): Promise<void>
  status(): PipelineStatus
  /** Rejects when the pipeline is running. */
  replay(from: number, to: number): Promise<void>
  /** The records that failed under 'dead-letter', in order (added 29 Nov 2026: they were kept but could not be read). */
  deadLetters(): { record: unknown; stage: string; error: unknown }[]
  on<E extends DataPipelineEvent>(event: E, fn: (data: DataPipelineEventMap[E]) => void): Unsubscribe
}

// ---- Implementation ------------------------------------------------------

/** Create an ETL data pipeline with extract-transform-load stages and error policies. */
export function dataPipeline<T = unknown>(config: DataPipelineConfig<T>): DataPipeline {
  const {
    sources,
    stages,
    destinations,
    errorPolicy,
    dedupKey,
    dedupSize,
    maxRecords,
  } = config

  const events: Emitter<DataPipelineEventMap> = createEmitter<DataPipelineEventMap>()

  // Dedup cache (L3 cache). Until 25 Dec 2026 it remembered the last 10,000 keys and said so nowhere:
  // a source that gave 10,001 records on every call was loaded again and again, and never ended.
  const dedupCache = dedupKey ? createCache<string, boolean>({ maxSize: dedupSize }) : null
  let replaying = false
  let replayRange: [number, number] = [0, Infinity]  // which positions of the sources' output a replay takes

  // Metrics
  let _processed = 0
  let _failed = 0
  let _running = false
  let _stopRequested = false
  let _startTime = 0

  // Per-stage metrics
  const _stageMetrics: Record<string, { processed: number; failed: number; totalMs: number }> = {}
  for (const stage of stages) {
    _stageMetrics[stage.name] = { processed: 0, failed: 0, totalMs: 0 }
  }

  // Dead-letter queue
  const deadLetterQueue: { record: unknown; stage: string; error: unknown }[] = []

  // Throughput monitor (L3 monitor)
  let _throughputInterval: ReturnType<typeof setInterval> | null = null

  // Build L3 pipeline for stage orchestration
  // A record a stage filtered out (by returning null or undefined) passes the later stages
  // untouched. Until 29 Nov 2026 the marker was an ordinary object, which the next stage
  // transformed like a record, so a filtered record could come out and be loaded.
  const FILTERED = Symbol('filtered')

  function buildRecordPipeline() {
    let builder = createPipeline<unknown>()
    for (const stage of stages) {
      builder = builder.stage(
        stage.name,
        async (input: unknown) => {
          if (input === FILTERED) return FILTERED
          // Each stage counts and times what it did itself. Until 25 Dec 2026 avgMs was always 0, a
          // record that failed in the second stage was not counted by the first, and one the first
          // filtered out was counted by the second.
          const m = _stageMetrics[stage.name]
          const began = performance.now()
          try {
            // Validate if validator is provided
            if (stage.validate && !stage.validate(input as never)) {
              throw new Error(`Validation failed at stage "${stage.name}"`)
            }

            const result = await (stage.transform as (r: unknown) => unknown | Promise<unknown>)(input)
            m.processed++

            // If transform returns null/undefined, signal filtering via sentinel
            if (result === null || result === undefined) {
              return FILTERED
            }

            return result
          } catch (e) {
            m.failed++
            throw e
          } finally {
            m.totalMs += performance.now() - began
          }
        },
      )
    }
    return builder.build()
  }

  const recordPipeline = buildRecordPipeline()

  async function processRecord(record: unknown): Promise<Result<unknown, { stage: string; error: unknown }>> {
    if (_stopRequested) {
      return err({ stage: stages[0]?.name ?? 'unknown', error: new Error('Pipeline stopped') })
    }

    const pipelineResult = await recordPipeline.run(record)

    if (pipelineResult.kind === 'ok') {
      const output = pipelineResult.value
      // Check for filtered sentinel
      if (output === FILTERED) return ok(null)
      // Emit record:processed for each stage
      for (const stage of stages) {
        events.emit('record:processed', { record, stage: stage.name })
      }
      return ok(output)
    } else {
      // Pipeline error
      const { stage: stageName, error } = pipelineResult.error
      events.emit('stage:error', { stage: stageName, error, record })
      events.emit('record:failed', { record, stage: stageName, error })
      return err({ stage: stageName, error })
    }
  }

  // Until 25 Dec 2026 a setup that failed left the pipeline "running" for good: every later start did
  // nothing, and the sources set up before it were never torn down.
  async function runPipeline(): Promise<void> {
    const isSetUp: SourceConfig<T>[] = []
    try {
      await runSources(isSetUp)
    } finally {
      if (_throughputInterval !== null) {
        clearInterval(_throughputInterval)
        _throughputInterval = null
      }
      for (const source of isSetUp) {
        if (source.teardown) {
          try { await source.teardown() } catch { /* ignore */ }
        }
      }
      _running = false
    }
    events.emit('pipeline:complete', { processed: _processed, failed: _failed })
  }

  async function runSources(isSetUp: SourceConfig<T>[]): Promise<void> {
    _startTime = Date.now()

    // Setup sources
    for (const source of Object.values(sources)) {
      if (source.setup) await source.setup()
      isSetUp.push(source)
    }

    // Start throughput tracking
    _throughputInterval = setInterval(() => {
      const elapsed = (Date.now() - _startTime) / 1000
      const rps = elapsed > 0 ? _processed / elapsed : 0
      events.emit('throughput', { recordsPerSecond: rps })
    }, 1000)

    // Extract records from all sources
    let position = 0  // of the next record, counted over everything the sources hand out in this run
    let allDone = false
    let limitHit = false

    while (!allDone && !_stopRequested && !limitHit) {
      allDone = true
      for (const [name, source] of Object.entries(sources)) {
        if (_stopRequested) break

        let records: T[]
        try {
          records = await source.extract()
        } catch (e) {
          // Until 25 Dec 2026 nothing said so: the run ended as if the source had been empty.
          events.emit('stage:error', { stage: `extract:${name}`, error: e, record: undefined })
          continue
        }

        if (records.length > 0) {
          let fresh = 0

          for (const record of records) {
            if (_stopRequested) break
            if (maxRecords !== undefined && _processed >= maxRecords) {
              limitHit = true
              break
            }

            // A replay takes the records at positions from (included) to to (not included).
            const at = position++
            if (replaying && (at < replayRange[0] || at >= replayRange[1])) continue

            // Deduplication check. A key that cannot be made is a failure of the record: until
            // 25 Dec 2026 it ended the run, and the pipeline stayed "running" for good. Such a record is
            // remembered by its text: a source that gives its whole batch on every call would never end.
            let result: Result<unknown, { stage: string; error: unknown }> | null = null
            if (dedupKey && dedupCache) {
              try {
                const key = dedupKey(record)
                if (!replaying && dedupCache.has(key)) { // a replay reprocesses what was seen, and remembers it
                  continue // skip duplicate
                }
                dedupCache.set(key, true)
              } catch (error) {
                const text = 'no key: ' + inspect(record, { depth: null, maxArrayLength: null, maxStringLength: null })
                if (!replaying && dedupCache.has(text)) continue
                dedupCache.set(text, true)
                events.emit('stage:error', { stage: 'dedupKey', error, record })
                events.emit('record:failed', { record, stage: 'dedupKey', error })
                result = err({ stage: 'dedupKey', error })
              }
            }
            fresh++

            // Process through stages
            result ??= await processRecord(record)

            // Until 29 Nov 2026 a failed load was counted as processed and the error policy was
            // not applied to it: it is now a failure of the record like a failed stage.
            let failure: { stage: string; error: unknown } | null = isOk(result) ? null : result.error
            if (isOk(result) && result.value !== null) {
              for (const [destName, dest] of Object.entries(destinations)) {
                try {
                  await dest.load([result.value])
                } catch (e) {
                  events.emit('stage:error', { stage: `dest:${destName}`, error: e, record: result.value })
                  failure = { stage: `dest:${destName}`, error: e }
                  break
                }
              }
              if (failure === null) _processed++
            }
            if (failure !== null) {
              _failed++
              const { stage, error } = failure

              switch (errorPolicy) {
                case 'stop':
                  _stopRequested = true
                  break
                case 'dead-letter':
                  deadLetterQueue.push({ record, stage, error })
                  break
                case 'skip':
                  // continue to next record
                  break
              }
            }
          }
          // A source is polled until it gives nothing new. Until 29 Nov 2026 a round of nothing
          // but duplicates counted as new, so a source that gives its whole batch on every call
          // never ended with deduplication on.
          if (fresh > 0) allDone = false
        }
      }
      // Let timers and stop() run between rounds: the loop used to hold the event loop.
      await new Promise((resolve) => setImmediate(resolve))
    }
  }

  let _pipelinePromise: Promise<void> | null = null

  return {
    async start(): Promise<void> {
      if (_running) return
      _running = true
      _stopRequested = false
      _processed = 0
      _failed = 0
      for (const key of Object.keys(_stageMetrics)) {
        _stageMetrics[key] = { processed: 0, failed: 0, totalMs: 0 }
      }
      _pipelinePromise = runPipeline()
      await _pipelinePromise
    },

    async stop(): Promise<void> {
      _stopRequested = true
      // A run that failed to start has told its own caller.
      if (_pipelinePromise) await _pipelinePromise.catch(() => {})
      _running = false
    },

    status(): PipelineStatus {
      const elapsed = _startTime > 0 ? (Date.now() - _startTime) / 1000 : 0
      const throughput = elapsed > 0 ? _processed / elapsed : 0

      const stageMetrics: Record<string, { processed: number; failed: number; avgMs: number }> = {}
      for (const [name, m] of Object.entries(_stageMetrics)) {
        const total = m.processed + m.failed
        stageMetrics[name] = {
          processed: m.processed,
          failed: m.failed,
          avgMs: total > 0 ? m.totalMs / total : 0,
        }
      }

      return {
        running: _running,
        processed: _processed,
        failed: _failed,
        throughput,
        stageMetrics,
      }
    },

    async replay(from: number, to: number): Promise<void> {
      // Replay requires sources to support it (in a real system, sources would filter by time range).
      // The replayed records bypass the deduplication check, which keeps what it had seen and adds them. Until
      // 29 Nov 2026 the replay emptied it for good, so every record seen before and not replayed was
      // loaded again by the next run.
      // Until 25 Dec 2026 a replay during a run was let in: the two shared what is replayed, so the
      // run passed over its own records outside the range without a word, and stop() did not wait for it.
      if (_running) throw new Error('replay: the pipeline is running')
      _processed = 0
      _failed = 0
      _stopRequested = false
      _running = true
      // from and to are positions in what the sources hand out, counted from 0: decided 30 Nov 2026.
      // Until then both were ignored and every record was reprocessed. (The spec says "a time range";
      // a record carries no time, a source hands its records out in an order.)
      replayRange = [from, to]
      replaying = true
      try {
        _pipelinePromise = runPipeline()
        await _pipelinePromise
      } finally {
        replaying = false
      }
    },

    deadLetters() {
      return [...deadLetterQueue]
    },

    on<E extends DataPipelineEvent>(event: E, fn: (data: DataPipelineEventMap[E]) => void): Unsubscribe {
      return events.on(event as string & E, fn as (data: DataPipelineEventMap[typeof event]) => void)
    },
  }
}

export default { dataPipeline }
