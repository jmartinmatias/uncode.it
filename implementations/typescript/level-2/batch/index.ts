/**
 * batch — Level 2 Primitive
 * Batch processing with configurable size, flush interval, overflow strategy.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export type OverflowStrategy = 'drop-newest' | 'drop-oldest' | 'error'

export interface BatchProcessorOptions<T, R> {
  /** Maximum batch size before automatic flush. */
  size: number
  /** Interval in ms to auto-flush (0 = manual only). */
  flushInterval?: number
  /** Maximum buffer capacity (0 = unlimited). Default: 0. */
  maxBuffer?: number
  /** What to do when buffer is full. Default: 'error'. */
  overflow?: OverflowStrategy
  /** Function to process a batch. */
  process: (items: T[]) => R | Promise<R>
}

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

export class BatchOverflowError extends Error {
  constructor() {
    super('Batch buffer overflow')
    this.name = 'BatchOverflowError'
  }
}

// ─── Batch processor (stateful, auto-flush) ──────────────────────────────────

export function batchProcessor<T, R>(
  options: BatchProcessorOptions<T, R>,
): BatchProcessor<T, R> {
  const { size, flushInterval = 0, maxBuffer = 0, overflow = 'error', process } = options
  let buffer: T[] = []
  let timer: ReturnType<typeof setInterval> | null = null
  let closed = false

  if (flushInterval > 0) {
    timer = setInterval(() => {
      if (buffer.length > 0) flush()
    }, flushInterval)
  }

  async function flush(): Promise<R | undefined> {
    if (buffer.length === 0) return undefined
    const items = buffer
    buffer = []
    return process(items)
  }

  return {
    add(item: T): void {
      if (closed) throw new Error('BatchProcessor is closed')

      // Check overflow
      if (maxBuffer > 0 && buffer.length >= maxBuffer) {
        switch (overflow) {
          case 'drop-newest':
            return // silently drop the new item
          case 'drop-oldest':
            buffer.shift()
            break
          case 'error':
            throw new BatchOverflowError()
        }
      }

      buffer.push(item)

      // Auto-flush when batch size reached
      if (buffer.length >= size) {
        flush()
      }
    },

    flush,

    pending(): number {
      return buffer.length
    },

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

/** Split an array into chunks of at most batchSize. */
export function batch<T>(items: readonly T[], batchSize: number): T[][] {
  if (batchSize <= 0) throw new Error('batchSize must be positive')
  const result: T[][] = []
  for (let i = 0; i < items.length; i += batchSize) {
    result.push(items.slice(i, i + batchSize))
  }
  return result
}

/** Process items in batches with concurrency control. */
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

/** Take first n items from an array. */
export function take<T>(items: readonly T[], n: number): T[] {
  return items.slice(0, n)
}

export default { batch, batchBy, take, batchProcessor, BatchOverflowError }
