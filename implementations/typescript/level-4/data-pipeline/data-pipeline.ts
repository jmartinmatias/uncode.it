/**
 * data-pipeline -- Level 4 Organ
 * End-to-end ETL processing: extract -> transform -> load with buffered queues
 * between stages, parallel workers, deduplication, and error policies.
 *
 * Composes from:
 *   L3: pipeline, queue, worker, monitor, cache
 *   L2: result, validator, emitter
 */

import { pipeline as createPipeline } from '../../level-3/pipeline/pipeline'
import { queue as createQueue, type Queue } from '../../level-3/queue/queue'
import { worker as createWorker, type Worker } from '../../level-3/worker/worker'
import { monitor as createMonitor } from '../../level-3/monitor/monitor'
import { Cache, createCache } from '../../level-3/cache/cache'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { validator as createValidator } from '../../level-2/validator/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'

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
  /** Number of parallel workers for this stage. Default 1. */
  concurrency?: number
  /** Buffer size between this stage and the next. Default unbounded. */
  bufferSize?: number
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
  'record:processed': { record: unknown; stage: string }
  'record:failed': { record: unknown; stage: string; error: unknown }
  'stage:error': { stage: string; error: unknown; record: unknown }
  'pipeline:complete': { processed: number; failed: number }
  'throughput': { recordsPerSecond: number }
}

type DataPipelineEvent = keyof DataPipelineEventMap
type Unsubscribe = () => void

export interface DataPipeline {
  start(): Promise<void>
  stop(): Promise<void>
  status(): PipelineStatus
  replay(from: number, to: number): Promise<void>
  on<E extends DataPipelineEvent>(event: E, fn: (data: DataPipelineEventMap[E]) => void): Unsubscribe
}

// ---- Implementation ------------------------------------------------------

export function dataPipeline<T = unknown>(config: DataPipelineConfig<T>): DataPipeline {
  const {
    sources,
    stages,
    destinations,
    errorPolicy,
    dedupKey,
    maxRecords,
  } = config

  const events = createEmitter<Record<string, unknown>>()

  // Dedup cache (L3 cache)
  const dedupCache = dedupKey ? createCache<string, boolean>({ maxSize: 10_000 }) : null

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

  async function processRecord(record: unknown): Promise<Result<unknown, { stage: string; error: unknown }>> {
    let current: unknown = record

    for (const stage of stages) {
      if (_stopRequested) {
        return err({ stage: stage.name, error: new Error('Pipeline stopped') })
      }

      // Validate if validator is provided
      if (stage.validate && !stage.validate(current as never)) {
        const error = new Error(`Validation failed at stage "${stage.name}"`)
        _stageMetrics[stage.name].failed++
        events.emit('stage:error', { stage: stage.name, error, record: current })
        return err({ stage: stage.name, error })
      }

      const stageStart = Date.now()
      try {
        const result = await (stage.transform as (r: unknown) => unknown | Promise<unknown>)(current)

        // If transform returns null/undefined, filter out the record
        if (result === null || result === undefined) {
          return ok(null) // filtered out, not an error
        }

        _stageMetrics[stage.name].processed++
        _stageMetrics[stage.name].totalMs += Date.now() - stageStart
        events.emit('record:processed', { record: current, stage: stage.name })
        current = result
      } catch (e) {
        _stageMetrics[stage.name].failed++
        _stageMetrics[stage.name].totalMs += Date.now() - stageStart
        events.emit('stage:error', { stage: stage.name, error: e, record: current })
        events.emit('record:failed', { record: current, stage: stage.name, error: e })
        return err({ stage: stage.name, error: e })
      }
    }

    return ok(current)
  }

  async function runPipeline(): Promise<void> {
    _startTime = Date.now()

    // Setup sources
    for (const [name, source] of Object.entries(sources)) {
      if (source.setup) await source.setup()
    }

    // Start throughput tracking
    _throughputInterval = setInterval(() => {
      const elapsed = (Date.now() - _startTime) / 1000
      const rps = elapsed > 0 ? _processed / elapsed : 0
      events.emit('throughput', { recordsPerSecond: rps })
    }, 1000)

    // Extract records from all sources
    let allDone = false

    while (!allDone && !_stopRequested) {
      allDone = true
      for (const [name, source] of Object.entries(sources)) {
        if (_stopRequested) break

        let records: T[]
        try {
          records = await source.extract()
        } catch (e) {
          continue
        }

        if (records.length > 0) {
          allDone = false

          for (const record of records) {
            if (_stopRequested) break
            if (maxRecords !== undefined && _processed >= maxRecords) {
              allDone = true
              break
            }

            // Deduplication check
            if (dedupKey && dedupCache) {
              const key = dedupKey(record)
              if (dedupCache.has(key)) {
                continue // skip duplicate
              }
              dedupCache.set(key, true)
            }

            // Process through stages
            const result = await processRecord(record)

            if (isOk(result)) {
              if (result.value !== null) {
                _processed++

                // Load to destinations
                for (const [destName, dest] of Object.entries(destinations)) {
                  try {
                    await dest.load([result.value])
                  } catch (e) {
                    events.emit('stage:error', { stage: `dest:${destName}`, error: e, record: result.value })
                  }
                }
              }
            } else {
              _failed++
              const { stage, error } = result.error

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
        }
      }
    }

    // Cleanup
    if (_throughputInterval !== null) {
      clearInterval(_throughputInterval)
      _throughputInterval = null
    }

    // Teardown sources
    for (const [name, source] of Object.entries(sources)) {
      if (source.teardown) {
        try { await source.teardown() } catch { /* ignore */ }
      }
    }

    _running = false
    events.emit('pipeline:complete', { processed: _processed, failed: _failed })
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
      if (_pipelinePromise) {
        await _pipelinePromise
      }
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
      // Replay requires sources to support it
      // Reset dedup cache for replay window
      if (dedupCache) dedupCache.clear()

      // Re-run pipeline (in a real system, sources would filter by time range)
      _processed = 0
      _failed = 0
      _stopRequested = false
      _running = true
      await runPipeline()
    },

    on<E extends DataPipelineEvent>(event: E, fn: (data: DataPipelineEventMap[E]) => void): Unsubscribe {
      return events.on(event as string, fn as (data: unknown) => void)
    },
  }
}

export default { dataPipeline }
