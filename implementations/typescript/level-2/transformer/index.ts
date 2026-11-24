/**
 * transformer — Level 2 Primitive
 * Immutable builder for array transformation pipelines (map / filter / reduce / tap).
 * Each builder method returns a NEW builder -- original is never mutated.
 */

// ─── Step definitions ─────────────────────────────────────────────────────────

type MapStep<TIn, TOut> = { readonly kind: 'map'; readonly fn: (x: TIn) => TOut }
type FilterStep<T> = { readonly kind: 'filter'; readonly fn: (x: T) => boolean }
type ReduceStep<T, A> = { readonly kind: 'reduce'; readonly fn: (acc: A, x: T) => A; readonly init: A }
type TapStep<T> = { readonly kind: 'tap'; readonly fn: (current: T) => void }

type Step =
  | MapStep<unknown, unknown>
  | FilterStep<unknown>
  | ReduceStep<unknown, unknown>
  | TapStep<unknown>

function applySteps(steps: readonly Step[], input: unknown[]): unknown {
  let current: unknown = input
  for (const step of steps) {
    switch (step.kind) {
      case 'map':
        current = (current as unknown[]).map(step.fn)
        break
      case 'filter':
        current = (current as unknown[]).filter(step.fn)
        break
      case 'reduce':
        current = (current as unknown[]).reduce(step.fn, step.init)
        break
      case 'tap':
        // A tap looks; it must not be able to change what flows on, or the caller's own input.
        // So it is handed a copy of the items.
        step.fn(Array.isArray(current) ? [...current] : current)
        break
    }
  }
  return current
}

// ─── Element type extractor ──────────────────────────────────────────────────

type ElementOf<T> = T extends readonly (infer U)[] ? U : T

// ─── Builder ──────────────────────────────────────────────────────────────────

/** Immutable pipeline builder for array transformations. */
export interface TransformerBuilder<TIn, TOut> {
  /** Apply fn to each element. */
  map<TNext>(fn: (x: ElementOf<TOut>) => TNext): TransformerBuilder<TIn, TNext[]>
  /** Keep elements matching predicate. */
  filter(fn: (x: ElementOf<TOut>) => boolean): TransformerBuilder<TIn, TOut>
  /** Fold to single value. */
  reduce<TAcc>(fn: (acc: TAcc, x: ElementOf<TOut>) => TAcc, init: TAcc): TransformerBuilder<TIn, TAcc>
  /** Side-effect on current pipeline value (receives full current array/value). */
  tap(fn: (current: TOut) => void): TransformerBuilder<TIn, TOut>
  /** Build -- returns a reusable function that applies the pipeline to an input array. */
  build(): (input: TIn[]) => TOut
}

function createBuilder<TIn, TOut>(steps: readonly Step[]): TransformerBuilder<TIn, TOut> {
  return {
    map<TNext>(fn: (x: ElementOf<TOut>) => TNext): TransformerBuilder<TIn, TNext[]> {
      return createBuilder<TIn, TNext[]>([...steps, { kind: 'map', fn: fn as (x: unknown) => unknown }])
    },

    filter(fn: (x: ElementOf<TOut>) => boolean): TransformerBuilder<TIn, TOut> {
      return createBuilder<TIn, TOut>([...steps, { kind: 'filter', fn: fn as (x: unknown) => boolean }])
    },

    reduce<TAcc>(fn: (acc: TAcc, x: ElementOf<TOut>) => TAcc, init: TAcc): TransformerBuilder<TIn, TAcc> {
      return createBuilder<TIn, TAcc>([...steps, { kind: 'reduce', fn: fn as (acc: unknown, x: unknown) => unknown, init }])
    },

    tap(fn: (current: TOut) => void): TransformerBuilder<TIn, TOut> {
      return createBuilder<TIn, TOut>([...steps, { kind: 'tap', fn: fn as (current: unknown) => void }])
    },

    build(): (input: TIn[]) => TOut {
      const captured = [...steps]
      return (input: TIn[]) => applySteps(captured, input as unknown[]) as TOut
    },
  }
}

/**
 * Create an immutable pipeline builder. Chain `.map()`, `.filter()`, `.reduce()`,
 * `.tap()` operations and finalise with `.build()` to get a reusable function.
 *
 * @example
 * const t = transformer<number>().map(x => x * 2).filter(x => x > 4).build()
 * t([1, 2, 3]) // [6]
 */
export function transformer<TIn, TOut = TIn[]>(): TransformerBuilder<TIn, TOut> {
  return createBuilder<TIn, TOut>([])
}

// ─── Several items at once ────────────────────────────────────────────────────

/**
 * Work on the items with at most `concurrency` of them in progress at once.
 *
 * The results come back in the order of the items, whichever finished first. The first failure
 * rejects, and no item is started after it; items already started run to their end. The work
 * may be a plain function or an async one.
 *
 * @example
 * await parallel(urls, fetchOne, 4)
 */
export async function parallel<T, U>(
  items: readonly T[],
  work: (item: T, index: number) => U | Promise<U>,
  concurrency: number,
): Promise<U[]> {
  if (!(concurrency >= 1) || (concurrency !== Infinity && !Number.isInteger(concurrency))) {
    throw new RangeError('concurrency must be a whole number of 1 or more')
  }
  const results = new Array<U>(items.length)
  let next = 0
  let failed = false
  let failure: unknown
  const worker = async (): Promise<void> => {
    while (!failed && next < items.length) {
      const i = next++
      try {
        results[i] = await work(items[i], i)
      } catch (error) {
        if (!failed) { failed = true; failure = error }
        return
      }
    }
  }
  const workers: Promise<void>[] = []
  for (let w = 0; w < Math.min(concurrency, items.length); w++) workers.push(worker())
  await Promise.all(workers)
  if (failed) throw failure
  return results
}

export default { transformer, parallel }
