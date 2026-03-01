/**
 * pipe — Level 1 Primitive
 * Left-to-right function composition. The backbone of data flow.
 */

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function pipe<T>(...fns: Array<(arg: any) => any>): (input: T) => any {
  if (fns.length === 0) return (input: T) => input
  if (fns.length === 1) return fns[0]
  return (input: T) => fns.reduce((acc, fn) => fn(acc), input)
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function pipeAsync<T>(...fns: Array<(arg: any) => any | Promise<any>>): (input: T) => Promise<any> {
  return async (input: T) => {
    let acc: unknown = input
    for (const fn of fns) {
      acc = await fn(acc)
    }
    return acc
  }
}

export default { pipe, pipeAsync }
