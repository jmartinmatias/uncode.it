/**
 * list — Level 2 Primitive
 * Immutable singly-linked list with structural sharing.
 *
 * list<T> = Nil | Cons(head: T, tail: list<T>)
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** An immutable singly-linked list: either Nil or Cons. */
export type List<T> = Nil | Cons<T>

/** Empty list sentinel. */
export interface Nil {
  readonly kind: 'nil'
}

/** A non-empty list node with a head element and a tail list. */
export interface Cons<T> {
  readonly kind: 'cons'
  readonly head: T
  readonly tail: List<T>
}

// ─── Constructors ────────────────────────────────────────────────────────────

const NIL: Nil = Object.freeze({ kind: 'nil' }) as Nil

/** Create an empty list. */
export function nil<T = never>(): List<T> {
  return NIL as List<T>
}

/** Prepend an element to a list (O(1) with structural sharing). */
export function cons<T>(head: T, tail: List<T>): Cons<T> {
  // Frozen: the list is immutable for real, not only in its types. A write to head or tail
  // throws in strict code and is ignored elsewhere; it never changes the list.
  return Object.freeze({ kind: 'cons', head, tail }) as Cons<T>
}

/** A count of elements: a whole number, zero or more. 2.5 counts as 2; NaN and negatives as 0. */
function wholeCount(n: number): number {
  if (!(n > 0)) return 0
  return n === Infinity ? n : Math.floor(n)
}

/** Whether a value is one of this brick's lists. */
function isList(value: unknown): value is List<unknown> {
  if (typeof value !== 'object' || value === null) return false
  const kind = (value as { kind?: unknown }).kind
  return kind === 'nil' || (kind === 'cons' && 'tail' in value)
}

/** The default "is equal" for elements: the same value, NaN equal to itself, and lists inside lists compared as lists. */
function sameElement(a: unknown, b: unknown): boolean {
  if (a === b || (a !== a && b !== b)) return true
  return isList(a) && isList(b) && equals(a, b)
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

/** Check if a list is empty. */
export function isEmpty<T>(list: List<T>): list is Nil {
  return list.kind === 'nil'
}

/** Get the first element. Throws on empty list. */
export function head<T>(list: List<T>): T {
  if (list.kind === 'nil') throw new Error('head called on empty list')
  return list.head
}

/** Get all elements except the first. Throws on empty list. */
export function tail<T>(list: List<T>): List<T> {
  if (list.kind === 'nil') throw new Error('tail called on empty list')
  return list.tail
}

/** Get the number of elements (O(n)). */
export function length<T>(list: List<T>): number {
  let count = 0
  let current = list
  while (current.kind === 'cons') {
    count++
    current = current.tail
  }
  return count
}

// ─── Transformations (iterative to avoid stack overflow) ─────────────────────

/** Apply a function to each element, returning a new list. */
export function map<T, U>(list: List<T>, fn: (value: T) => U): List<U> {
  const items: U[] = []
  let current: List<T> = list
  while (current.kind === 'cons') {
    items.push(fn(current.head))
    current = current.tail
  }
  let result: List<U> = nil()
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

/** Keep elements matching predicate. */
export function filter<T>(list: List<T>, predicate: (value: T) => boolean): List<T> {
  const items: T[] = []
  let current: List<T> = list
  while (current.kind === 'cons') {
    if (predicate(current.head)) items.push(current.head)
    current = current.tail
  }
  let result: List<T> = nil()
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

/** Map each element to a list and concatenate the results. */
export function flatMap<T, U>(list: List<T>, fn: (value: T) => List<U>): List<U> {
  const items: U[] = []
  let current: List<T> = list
  while (current.kind === 'cons') {
    let sub = fn(current.head)
    while (sub.kind === 'cons') {
      items.push(sub.head)
      sub = sub.tail
    }
    current = current.tail
  }
  let result: List<U> = nil()
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

/** Left fold: reduce list to a single value. */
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

/** Concatenate two lists (preserves structural sharing of list2). */
export function append<T>(list1: List<T>, list2: List<T>): List<T> {
  if (list1.kind === 'nil') return list2
  if (list2.kind === 'nil') return list1
  const items: T[] = toArray(list1)
  let result: List<T> = list2
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

/** Reverse a list. */
export function reverse<T>(list: List<T>): List<T> {
  let acc: List<T> = nil()
  let current = list
  while (current.kind === 'cons') {
    acc = cons(current.head, acc)
    current = current.tail
  }
  return acc
}

/** Take first n elements. */
export function take<T>(list: List<T>, n: number): List<T> {
  const items: T[] = []
  let current: List<T> = list
  let remaining = wholeCount(n)
  while (remaining > 0 && current.kind === 'cons') {
    items.push(current.head)
    current = current.tail
    remaining--
  }
  let result: List<T> = nil()
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

/** Drop first n elements. O(n) skip, structural sharing of the tail. */
export function drop<T>(list: List<T>, n: number): List<T> {
  let current = list
  let remaining = wholeCount(n)
  while (remaining > 0 && current.kind === 'cons') {
    current = current.tail
    remaining--
  }
  return current
}

/** Zip two lists pairwise. Stops at the shorter list. */
export function zip<A, B>(listA: List<A>, listB: List<B>): List<[A, B]> {
  const items: [A, B][] = []
  let a: List<A> = listA
  let b: List<B> = listB
  while (a.kind === 'cons' && b.kind === 'cons') {
    items.push([a.head, b.head])
    a = a.tail
    b = b.tail
  }
  let result: List<[A, B]> = nil()
  for (let i = items.length - 1; i >= 0; i--) {
    result = cons(items[i], result)
  }
  return result
}

// ─── Equality ────────────────────────────────────────────────────────────────

/** Compare two lists for structural equality. */
export function equals<T>(
  list1: List<T>,
  list2: List<T>,
  eqFn?: (a: T, b: T) => boolean,
): boolean {
  const eq = eqFn ?? sameElement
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
