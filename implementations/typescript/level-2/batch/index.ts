/**
 * batch — Level 2 Primitive
 * Batch processing with configurable size, flush interval, overflow strategy.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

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
  /**
   * Told when a flush that nobody is waiting for fails: one started by a full batch or by the
   * interval. It gets the error and the items of that batch. Without it such a failure is
   * dropped. A flush you call yourself, and close, still reject to you.
   */
  readonly onError?: (error: unknown, items: T[]) => void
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
    onError,
  } = options

  checkSize(size, 'size')

  let buffer: T[] = []
  let timer: ReturnType<typeof setInterval> | null = null
  let closed = false

  const flush = async (): Promise<R | undefined> => {
    if (buffer.length === 0) return undefined
    const items = buffer
    buffer = []
    return process(items)
  }

  // A flush nobody awaits must not end the program when the work fails.
  const flushUnwatched = (): void => {
    if (buffer.length === 0) return
    const items = buffer
    flush().catch((error: unknown) => {
      try { onError?.(error, items) } catch { /* the handler's own failure has nowhere to go */ }
    })
  }

  if (flushInterval > 0) {
    // An interval longer than one timer can hold (Infinity too) counts as the longest one, about
    // 24.8 days. Before, it flushed every millisecond.
    timer = setInterval(flushUnwatched, Math.min(flushInterval, MAX_TIMER_MS))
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

      if (buffer.length >= size) flushUnwatched()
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

/** A batch size is a whole number above zero, or Infinity for "all in one". NaN and fractions are refused. */
function checkSize(size: number, name: string): void {
  if (!(size > 0)) throw new Error(`${name} must be positive`)
  if (size !== Infinity && !Number.isInteger(size)) throw new Error(`${name} must be a whole number`)
}

/**
 * Split an array into chunks of at most `batchSize`.
 *
 * @example
 * batch([1, 2, 3, 4, 5], 2) // [[1, 2], [3, 4], [5]]
 */
export function batch<T>(items: readonly T[], batchSize: number): T[][] {
  checkSize(batchSize, 'batchSize')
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
