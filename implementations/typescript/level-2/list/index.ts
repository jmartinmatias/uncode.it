/**
 * list — Level 2 Primitive
 * Immutable singly-linked list with structural sharing.
 *
 * list<T> = Nil | Cons(head: T, tail: list<T>)
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export type List<T> = Nil | Cons<T>

export interface Nil {
  readonly kind: 'nil'
}

export interface Cons<T> {
  readonly kind: 'cons'
  readonly head: T
  readonly tail: List<T>
}

// ─── Constructors ────────────────────────────────────────────────────────────

const NIL: Nil = { kind: 'nil' }

export function nil<T = never>(): List<T> {
  return NIL as List<T>
}

export function cons<T>(head: T, tail: List<T>): Cons<T> {
  return { kind: 'cons', head, tail }
}

/** Create a list from an array. */
export function fromArray<T>(arr: readonly T[]): List<T> {
  let result: List<T> = nil()
  for (let i = arr.length - 1; i >= 0; i--) {
    result = cons(arr[i], result)
  }
  return result
}

/** Convert a list to an array. */
export function toArray<T>(list: List<T>): T[] {
  const result: T[] = []
  let current = list
  while (current.kind === 'cons') {
    result.push(current.head)
    current = current.tail
  }
  return result
}

// ─── Core Operations ─────────────────────────────────────────────────────────

export function isEmpty<T>(list: List<T>): list is Nil {
  return list.kind === 'nil'
}

export function head<T>(list: List<T>): T {
  if (list.kind === 'nil') throw new Error('head called on empty list')
  return list.head
}

export function tail<T>(list: List<T>): List<T> {
  if (list.kind === 'nil') throw new Error('tail called on empty list')
  return list.tail
}

export function length<T>(list: List<T>): number {
  let count = 0
  let current = list
  while (current.kind === 'cons') {
    count++
    current = current.tail
  }
  return count
}

// ─── Transformations ─────────────────────────────────────────────────────────

export function map<T, U>(list: List<T>, fn: (value: T) => U): List<U> {
  if (list.kind === 'nil') return nil()
  return cons(fn(list.head), map(list.tail, fn))
}

export function filter<T>(list: List<T>, predicate: (value: T) => boolean): List<T> {
  if (list.kind === 'nil') return nil()
  if (predicate(list.head)) return cons(list.head, filter(list.tail, predicate))
  return filter(list.tail, predicate)
}

export function flatMap<T, U>(list: List<T>, fn: (value: T) => List<U>): List<U> {
  if (list.kind === 'nil') return nil()
  return append(fn(list.head), flatMap(list.tail, fn))
}

export function fold<T, R>(list: List<T>, initial: R, fn: (acc: R, value: T) => R): R {
  let acc = initial
  let current = list
  while (current.kind === 'cons') {
    acc = fn(acc, current.head)
    current = current.tail
  }
  return acc
}

// ─── Structural operations ───────────────────────────────────────────────────

export function append<T>(list1: List<T>, list2: List<T>): List<T> {
  if (list1.kind === 'nil') return list2
  return cons(list1.head, append(list1.tail, list2))
}

export function reverse<T>(list: List<T>): List<T> {
  return fold<T, List<T>>(list, nil(), (acc, x) => cons(x, acc))
}

export function take<T>(list: List<T>, n: number): List<T> {
  if (n <= 0 || list.kind === 'nil') return nil()
  return cons(list.head, take(list.tail, n - 1))
}

export function drop<T>(list: List<T>, n: number): List<T> {
  let current = list
  let remaining = n
  while (remaining > 0 && current.kind === 'cons') {
    current = current.tail
    remaining--
  }
  return current
}

export function zip<A, B>(listA: List<A>, listB: List<B>): List<[A, B]> {
  if (listA.kind === 'nil' || listB.kind === 'nil') return nil()
  return cons<[A, B]>([listA.head, listB.head], zip(listA.tail, listB.tail))
}

// ─── Equality ────────────────────────────────────────────────────────────────

export function equals<T>(
  list1: List<T>,
  list2: List<T>,
  eqFn?: (a: T, b: T) => boolean,
): boolean {
  const eq = eqFn ?? ((a: T, b: T) => a === b)
  let a = list1
  let b = list2
  while (a.kind === 'cons' && b.kind === 'cons') {
    if (!eq(a.head, b.head)) return false
    a = a.tail
    b = b.tail
  }
  return a.kind === b.kind
}

export default {
  nil, cons, fromArray, toArray,
  isEmpty, head, tail, length,
  map, filter, flatMap, fold,
  append, reverse, take, drop, zip,
  equals,
}
