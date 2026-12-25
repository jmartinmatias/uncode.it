/**
 * pool — Level 2 Primitive
 * Resource pool with acquire/release, max size, health checks, and timeout.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** The longest wait one JavaScript timer can hold. A longer one fires after 1 ms. */
const MAX_TIMER_MS = 2147483647

/** Configuration for a resource pool. */
export interface PoolOptions<T> {
  /** Maximum pool size. Default: 10. */
  readonly size?: number
  /** Acquisition timeout in milliseconds. Default: 30000. Infinity: no limit. */
  readonly timeout?: number
  /** Optional health check -- return false to discard and recreate. */
  readonly healthCheck?: (resource: T) => boolean | Promise<boolean>
  /** Called when a resource is destroyed. */
  readonly onDestroy?: (resource: T) => void | Promise<void>
}

/** Error from pool operations. */
export class PoolError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'PoolError'
  }
}

/** Thrown when acquisition times out. */
export class PoolTimeoutError extends PoolError {
  constructor() {
    super('Timeout waiting for resource')
    this.name = 'PoolTimeoutError'
  }
}

/** Resource pool handle. */
export interface Pool<T> {
  /** Acquire a resource. Waits if pool is exhausted (up to timeout). */
  acquire(): Promise<T>
  /** Release a resource back to the pool. */
  release(resource: T): void
  /** Get current stats. */
  stats(): { size: number; available: number; inUse: number }
  /** Close the pool and destroy every idle resource. If one fails to go, the first error comes at the end. */
  close(): Promise<void>
}

// ─── Implementation ──────────────────────────────────────────────────────────

/**
 * Create a resource pool with acquire/release, health checks, and timeout.
 *
 * @example
 * const p = pool(() => createConnection(), { size: 5, timeout: 10000 })
 * const conn = await p.acquire()
 * // ... use conn ...
 * p.release(conn)
 */
export function pool<T>(
  createFn: () => T | Promise<T>,
  options: PoolOptions<T> = {},
): Pool<T> {
  const maxSize = options.size ?? 10
  const timeoutMs = options.timeout ?? 30_000
  const healthCheck = options.healthCheck
  const onDestroy = options.onDestroy

  const available: T[] = []
  const inUse = new Set<T>()
  const waiters: Array<{ resolve: (resource: T) => void; reject: (error: Error) => void }> = []
  let totalCreated = 0
  let closed = false
  // Resources being made or being health-checked: not idle, not handed out, but real.
  let busy = 0

  const createResource = async (): Promise<T> => {
    const resource = await createFn()
    totalCreated++
    return resource
  }

  const destroyResource = async (resource: T): Promise<void> => {
    if (onDestroy) await onDestroy(resource)
  }

  const isHealthy = async (resource: T): Promise<boolean> => {
    if (!healthCheck) return true
    try {
      return await healthCheck(resource)
    } catch {
      return false
    }
  }

  return {
    async acquire(): Promise<T> {
      if (closed) throw new PoolError('Pool is closed')

      while (available.length > 0) {
        const resource = available.pop()!
        // While it is being checked the resource is in neither list. It still counts
        // against the size, or another caller would see room that is not there.
        busy++
        let healthy: boolean
        try {
          healthy = await isHealthy(resource)
        } finally {
          busy--
        }
        if (healthy) {
          inUse.add(resource)
          return resource
        }
        totalCreated--
        await destroyResource(resource)
      }

      if (inUse.size + available.length + busy < maxSize) {
        // The slot is taken before the wait for the new resource. Until 24 Nov 2026 it was
        // taken after, so callers arriving together all saw room: a pool of size 2 asked
        // five times at once made five resources.
        busy++
        try {
          const resource = await createResource()
          inUse.add(resource)
          return resource
        } finally {
          busy--
        }
      }

      return new Promise<T>((resolve, reject) => {
        const entry = {
          resolve: (resource: T) => {
            clearTimeout(timer)
            resolve(resource)
          },
          reject: (error: Error) => {
            clearTimeout(timer)
            reject(error)
          },
        }

        // A limit longer than one timer can hold is waited in slices, and Infinity is no limit.
        // Before, both ran out after 1 ms.
        let timer: ReturnType<typeof setTimeout> | undefined
        const arm = (remaining: number): void => {
          if (remaining === Infinity) return
          const slice = Math.min(remaining, MAX_TIMER_MS)
          timer = setTimeout(() => {
            if (remaining > slice) { arm(remaining - slice); return }
            const idx = waiters.indexOf(entry)
            if (idx >= 0) waiters.splice(idx, 1)
            reject(new PoolTimeoutError())
          }, slice)
        }
        arm(timeoutMs)

        waiters.push(entry)
      })
    },

    release(resource: T): void {
      if (!inUse.has(resource)) {
        throw new PoolError('Resource not found in pool')
      }
      inUse.delete(resource)

      if (closed) {
        void destroyResource(resource)
        return
      }

      if (waiters.length > 0) {
        const waiter = waiters.shift()!
        inUse.add(resource)
        waiter.resolve(resource)
        return
      }

      available.push(resource)
    },

    stats: () => ({
      size: maxSize,
      available: available.length,
      inUse: inUse.size,
    }),

    async close(): Promise<void> {
      closed = true
      for (const waiter of waiters) {
        waiter.reject(new PoolError('Pool is closed'))
      }
      waiters.length = 0
      const failed: unknown[] = []
      while (available.length > 0) {
        // One that fails to go must not keep the others: until 25 Dec 2026 it ended the closing.
        await destroyResource(available.pop()!).catch((error: unknown) => failed.push(error))
      }
      if (failed.length > 0) throw failed[0]
    },
  }
}

/** Functional acquire helper. */
export const acquire = <T>(p: Pool<T>): Promise<T> => p.acquire()

/** Functional release helper. */
export const release = <T>(p: Pool<T>, resource: T): void => p.release(resource)

export default { pool, acquire, release, PoolError, PoolTimeoutError }
