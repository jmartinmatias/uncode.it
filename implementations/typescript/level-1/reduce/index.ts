/**
 * reduce — Level 1 Primitive
 * Accumulate a collection into a single value
 */

export function reduce<A, B = A>(
  reducer: (accumulator: B, element: A, index: number) => B,
  initialValue?: B
): (collection: A[]) => B {
  return (collection: A[]): B => {
    if (initialValue === undefined) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) {
        return collection[0] as unknown as B
      }
      let acc = collection[0] as unknown as B
      for (let i = 1; i < collection.length; i++) {
        acc = reducer(acc, collection[i], i)
      }
      return acc
    } else {
      let acc = initialValue
      for (let i = 0; i < collection.length; i++) {
        acc = reducer(acc, collection[i], i)
      }
      return acc
    }
  }
}

export function reduceAsync<A, B = A>(
  reducer: (accumulator: B, element: A, index: number) => B | Promise<B>,
  initialValue?: B
): (collection: A[]) => Promise<B> {
  return async (collection: A[]): Promise<B> => {
    if (initialValue === undefined) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) {
        return collection[0] as unknown as B
      }
      let acc = collection[0] as unknown as B
      for (let i = 1; i < collection.length; i++) {
        acc = await reducer(acc, collection[i], i)
      }
      return acc
    } else {
      let acc = initialValue
      for (let i = 0; i < collection.length; i++) {
        acc = await reducer(acc, collection[i], i)
      }
      return acc
    }
  }
}

export default { reduce, reduceAsync }
