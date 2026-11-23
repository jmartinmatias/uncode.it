/**
 * race -- Level 1 Primitive
 *
 * Run multiple async functions concurrently -- first to complete wins.
 * Composable: `race(fn1, fn2)` returns a pipe-friendly function.
 */

/** An async (or sync) function from A to B. */
type AsyncFn<A, B> = (input: A) => B | Promise<B>

/**
 * Race multiple functions: start all concurrently with the same input,
 * resolve/reject with whichever settles first.
 *
 * @param fns - Functions to race (must provide at least one)
 * @returns A composable function `(input) => Promise<B>`
 * @throws TypeError if called with zero functions
 */
const raceImpl = <A, B>(
  ...fns: Array<AsyncFn<A, B>>
): (input: A) => Promise<B> =>
  (input) => {
    if (fns.length === 0) {
      return Promise.reject(new TypeError('race requires at least one function'))
    }
    return Promise.race(
      fns.map((fn) => Promise.resolve().then(() => fn(input))),
    )
  }

/**
 * Like `race`, but ignores rejections and resolves with the first
 * successful result. Rejects only if all functions reject, with the last
 * rejection to arrive.
 *
 * @param fns - Functions to race (must provide at least one)
 * @returns A composable function `(input) => Promise<B>`
 * @throws TypeError if called with zero functions
 */
const settledImpl = <A, B>(
  ...fns: Array<AsyncFn<A, B>>
): (input: A) => Promise<B> =>
  (input) => {
    if (fns.length === 0) {
      return Promise.reject(new TypeError('race.settled requires at least one function'))
    }
    return new Promise<B>((resolve, reject) => {
      let settled = false
      let rejectionCount = 0
      const total = fns.length

      for (const fn of fns) {
        Promise.resolve()
          .then(() => fn(input))
          .then(
            (result) => {
              if (!settled) {
                settled = true
                resolve(result)
              }
            },
            (error) => {
              // When all fail, the last failure to arrive is what comes out (spec S8). Before, a
              // new Error('All functions rejected') replaced it and every real error was lost.
              rejectionCount++
              if (rejectionCount === total && !settled) {
                settled = true
                reject(error)
              }
            },
          )
      }
    })
  }

/** Race with an attached `.settled` variant. */
export const race = Object.assign(raceImpl, { settled: settledImpl })

export default { race }
