/**
 * timeout — Level 1 Primitive
 * Bounded execution with time limit
 */

export class TimeoutError extends Error {
  constructor(message?: string) {
    super(message ?? 'Operation timed out')
    this.name = 'TimeoutError'
  }
}

export interface TimeoutOptions {
  onTimeout?: () => void
  message?: string
}

export async function timeout<T>(
  operation: () => T | Promise<T>,
  ms: number,
  options?: TimeoutOptions
): Promise<T> {
  if (ms <= 0) {
    options?.onTimeout?.()
    throw new TimeoutError(options?.message)
  }

  return new Promise<T>((resolve, reject) => {
    let timer: ReturnType<typeof setTimeout> | null = setTimeout(() => {
      timer = null
      options?.onTimeout?.()
      reject(new TimeoutError(options?.message))
    }, ms)

    Promise.resolve()
      .then(() => operation())
      .then(
        (result) => {
          if (timer !== null) {
            clearTimeout(timer)
            timer = null
          }
          resolve(result)
        },
        (error) => {
          if (timer !== null) {
            clearTimeout(timer)
            timer = null
          }
          reject(error)
        }
      )
  })
}

export default { timeout, TimeoutError }
