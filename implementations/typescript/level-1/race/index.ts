/**
 * race — Level 1 Primitive
 * Run multiple async functions concurrently — first to complete wins.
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
