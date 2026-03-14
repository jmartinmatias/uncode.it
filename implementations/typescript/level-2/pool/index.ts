/**
 * pool — Level 2 Primitive
 * Resource pool with acquire/release, max size, health checks.
 *
 * Design notes (performance):
 * - `currentTotal` is recomputed as `inUse.size + available.length` on each
 *   acquire. This avoids stale-counter bugs when resources are destroyed
 *   (e.g. failing health checks decrement `totalCreated`). The addition is
 *   O(1) and cheaper than tracking a separate mutable counter.
 * - `waiters.findIndex()` on timeout is O(n) in the number of waiting
 *   callers. In practice the waiter queue is small (bounded by concurrent
 *   callers). A Map<resolve, index> would add complexity for negligible gain.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export interface PoolOptions<T> {
  /** Maximum pool size. Default: 10. */
  size?: number
  /** Acquisition timeout in milliseconds. Default: 30000. */
  timeout?: number
  /** Optional health check — return false to discard and recreate. */
  healthCheck?: (resource: T) => boolean | Promise<boolean>
  /** Called when a resource is created. */
  onDestroy?: (resource: T) => void | Promise<void>
}

export class PoolError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'PoolError'
  }
}

export class PoolTimeoutError extends PoolError {
  constructor() {
    super('Timeout waiting for resource')
    this.name = 'PoolTimeoutError'
  }
}

export interface Pool<T> {
  /** Acquire a resource. Waits if pool is exhausted (up to timeout). */
  acquire(): Promise<T>
  /** Release a resource back to the pool. */
  release(resource: T): void
  /** Get current stats. */
  stats(): { size: number; available: number; inUse: number }
  /** Drain and close the pool. */
  close(): Promise<void>
}

// ─── Implementation ──────────────────────────────────────────────────────────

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

  async function createResource(): Promise<T> {
    const resource = await createFn()
    totalCreated++
    return resource
  }

  async function destroyResource(resource: T): Promise<void> {
    if (onDestroy) await onDestroy(resource)
  }

  async function isHealthy(resource: T): Promise<boolean> {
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

      // Try to get an available healthy resource
      while (available.length > 0) {
        const resource = available.pop()!
        if (await isHealthy(resource)) {
          inUse.add(resource)
          return resource
        }
        // Unhealthy — destroy and try next
        totalCreated--
        await destroyResource(resource)
      }

      // Create new if under limit
      const currentTotal = inUse.size + available.length
      if (currentTotal < maxSize) {
        const resource = await createResource()
        inUse.add(resource)
        return resource
      }

      // Wait for a release
      return new Promise<T>((resolve, reject) => {
        const timer = setTimeout(() => {
          const idx = waiters.findIndex((w) => w.resolve === resolve)
          if (idx >= 0) waiters.splice(idx, 1)
          reject(new PoolTimeoutError())
        }, timeoutMs)

        waiters.push({
          resolve: (resource: T) => {
            clearTimeout(timer)
            resolve(resource)
          },
          reject: (error: Error) => {
            clearTimeout(timer)
            reject(error)
          },
        })
      })
    },

    release(resource: T): void {
      if (!inUse.has(resource)) {
        throw new PoolError('Resource not found in pool')
      }
      inUse.delete(resource)

      if (closed) {
        destroyResource(resource)
        return
      }

      // If someone is waiting, give it directly
      if (waiters.length > 0) {
        const waiter = waiters.shift()!
        inUse.add(resource)
        waiter.resolve(resource)
        return
      }

      available.push(resource)
    },

    stats() {
      return {
        size: maxSize,
        available: available.length,
        inUse: inUse.size,
      }
    },

    async close(): Promise<void> {
      closed = true
      // Reject all waiters
      for (const waiter of waiters) {
        waiter.reject(new PoolError('Pool is closed'))
      }
      waiters.length = 0
      // Destroy available resources
      while (available.length > 0) {
        await destroyResource(available.pop()!)
      }
    },
  }
}

/** Functional acquire. */
export async function acquire<T>(p: Pool<T>): Promise<T> {
  return p.acquire()
}

/** Functional release. */
export function release<T>(p: Pool<T>, resource: T): void {
  p.release(resource)
}

export default { pool, acquire, release, PoolError, PoolTimeoutError }
