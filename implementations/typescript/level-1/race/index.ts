/**
 * race — Level 1 Primitive
 *
 * Run multiple async functions concurrently — first to complete wins.
 *
 * **Design decisions:**
 * - Uses `Promise.race` semantics: losing promises continue to run but their
 *   results are ignored. This matches the standard JS Promise.race behavior.
 *   Cancellation of losing operations is the caller's responsibility (e.g.,
 *   using `AbortController`). This is intentional — cooperative cancellation
 *   is a separate concern that should compose with race, not be built in.
 * - `race.settled` ignores rejections and resolves with the first success.
 *   If all reject, it rejects with a generic "All functions rejected" error.
 *   Individual error details are intentionally not exposed to avoid leaking
 *   internal failure information in composed pipelines.
 */

type AsyncFn<A, B> = (input: A) => B | Promise<B>

function raceImpl<A, B>(
  ...fns: Array<AsyncFn<A, B>>
): (input: A) => Promise<B> {
  return (input: A): Promise<B> => {
    if (fns.length === 0) {
      return Promise.reject(new TypeError('race requires at least one function'))
    }
    return Promise.race(fns.map(fn => Promise.resolve().then(() => fn(input))))
  }
}

function settledImpl<A, B>(
  ...fns: Array<AsyncFn<A, B>>
): (input: A) => Promise<B> {
  return (input: A): Promise<B> => {
    if (fns.length === 0) {
      return Promise.reject(new TypeError('race.settled requires at least one function'))
    }
    return new Promise<B>((resolve, reject) => {
      let resolved = false
      let rejectionCount = 0
      for (const fn of fns) {
        Promise.resolve()
          .then(() => fn(input))
          .then(
            (result) => {
              if (!resolved) {
                resolved = true
                resolve(result)
              }
            },
            (_err) => {
              rejectionCount++
              if (rejectionCount === fns.length && !resolved) {
                reject(new Error('All functions rejected'))
              }
            }
          )
      }
    })
  }
}

export const race = Object.assign(raceImpl, { settled: settledImpl })

export default { race }
