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

export default { transformer }
