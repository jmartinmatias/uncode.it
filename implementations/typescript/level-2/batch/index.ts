/**
 * batch — Level 2 Primitive
 * Batch processing with configurable size, flush interval, overflow strategy.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** Strategy for handling buffer overflow. */
export type OverflowStrategy = 'drop-newest' | 'drop-oldest' | 'error'

/** Configuration for a stateful batch processor. */
export interface BatchProcessorOptions<T, R> {
  /** Maximum batch size before automatic flush. */
  readonly size: number
  /** Interval in ms to auto-flush (0 = manual only). Default: 0. */
  readonly flushInterval?: number
  /** Maximum buffer capacity (0 = unlimited). Default: 0. */
  readonly maxBuffer?: number
  /** What to do when buffer is full. Default: 'error'. */
  readonly overflow?: OverflowStrategy
  /** Function to process a batch. */
  readonly process: (items: T[]) => R | Promise<R>
}

/** Handle for a stateful batch processor. */
export interface BatchProcessor<T, R> {
  /** Add an item to the current batch. */
  add(item: T): void
  /** Manually flush the current batch. */
  flush(): Promise<R | undefined>
  /** Get the current buffered items count. */
  pending(): number
  /** Close the processor, flushing remaining items. */
  close(): Promise<R | undefined>
}

/** Error thrown when the buffer overflows with 'error' strategy. */
export class BatchOverflowError extends Error {
  constructor() {
    super('Batch buffer overflow')
    this.name = 'BatchOverflowError'
  }
}

// ─── Batch processor (stateful, auto-flush) ──────────────────────────────────

/**
 * Create a stateful batch processor with configurable size, auto-flush interval,
 * and overflow strategies.
 *
 * @example
 * const bp = batchProcessor({ size: 3, process: items => items.length })
 * bp.add(1); bp.add(2); bp.add(3) // auto-flushes
 */
export function batchProcessor<T, R>(
  options: BatchProcessorOptions<T, R>,
): BatchProcessor<T, R> {
  const {
    size,
    flushInterval = 0,
    maxBuffer = 0,
    overflow = 'error',
    process,
  } = options

  if (size <= 0) throw new Error('size must be positive')

  let buffer: T[] = []
  let timer: ReturnType<typeof setInterval> | null = null
  let closed = false

  const flush = async (): Promise<R | undefined> => {
    if (buffer.length === 0) return undefined
    const items = buffer
    buffer = []
    return process(items)
  }

  if (flushInterval > 0) {
    timer = setInterval(() => {
      if (buffer.length > 0) void flush()
    }, flushInterval)
  }

  return {
    add(item: T): void {
      if (closed) throw new Error('BatchProcessor is closed')

      if (maxBuffer > 0 && buffer.length >= maxBuffer) {
        switch (overflow) {
          case 'drop-newest':
            return
          case 'drop-oldest':
            buffer.shift()
            break
          case 'error':
            throw new BatchOverflowError()
        }
      }

      buffer.push(item)

      if (buffer.length >= size) {
        void flush()
      }
    },

    flush,

    pending: () => buffer.length,

    async close(): Promise<R | undefined> {
      closed = true
      if (timer !== null) {
        clearInterval(timer)
        timer = null
      }
      return flush()
    },
  }
}

// ─── Pure batch (stateless) ──────────────────────────────────────────────────

/**
 * Split an array into chunks of at most `batchSize`.
 *
 * @example
 * batch([1, 2, 3, 4, 5], 2) // [[1, 2], [3, 4], [5]]
 */
export function batch<T>(items: readonly T[], batchSize: number): T[][] {
  if (batchSize <= 0) throw new Error('batchSize must be positive')
  if (items.length === 0) return []
  const result: T[][] = []
  for (let i = 0; i < items.length; i += batchSize) {
    result.push(items.slice(i, i + batchSize))
  }
  return result
}

/**
 * Process items in sequential batches with concurrency control.
 *
 * @example
 * await batchBy([1, 2, 3, 4], 2, batch => batch.map(x => x * 2))
 * // [[2, 4], [6, 8]]
 */
export async function batchBy<T, R>(
  items: readonly T[],
  batchSize: number,
  processFn: (batch: T[]) => R | Promise<R>,
): Promise<R[]> {
  const chunks = batch(items, batchSize)
  const results: R[] = []
  for (const chunk of chunks) {
    results.push(await processFn(chunk))
  }
  return results
}

/**
 * Take first n items from an array.
 *
 * @example
 * take([1, 2, 3, 4, 5], 2) // [1, 2]
 */
export function take<T>(items: readonly T[], n: number): T[] {
  return items.slice(0, Math.max(0, n))
}

export default { batch, batchBy, take, batchProcessor, BatchOverflowError }
