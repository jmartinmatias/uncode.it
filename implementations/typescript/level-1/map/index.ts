/**
 * map — Level 1 Primitive
 * Apply a transformation function to each element in a collection
 */

export function map<A, B>(
  fn: (element: A, index: number) => B
): (collection: A[]) => B[] {
  return (collection: A[]): B[] => {
    const result: B[] = []
    for (let i = 0; i < collection.length; i++) {
      result.push(fn(collection[i], i))
    }
    return result
  }
}

export function mapAsync<A, B>(
  fn: (element: A, index: number) => B | Promise<B>
): (collection: A[]) => Promise<B[]> {
  return async (collection: A[]): Promise<B[]> => {
    const promises: Promise<B>[] = []
    for (let i = 0; i < collection.length; i++) {
      promises.push(Promise.resolve(fn(collection[i], i)))
    }
    return Promise.all(promises)
  }
}

export default { map, mapAsync }
