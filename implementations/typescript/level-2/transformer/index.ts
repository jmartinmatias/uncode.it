/**
 * transformer — Level 2 Primitive
 * Immutable builder for array transformation pipelines (map / filter / reduce / tap).
 * Each builder method returns a NEW builder — original is never mutated.
 */

// ─── Step definitions ─────────────────────────────────────────────────────────

type Step =
  | { kind: 'map';    fn: (x: unknown) => unknown }
  | { kind: 'filter'; fn: (x: unknown) => boolean }
  | { kind: 'reduce'; fn: (acc: unknown, x: unknown) => unknown; init: unknown }
  | { kind: 'tap';    fn: (current: unknown) => void }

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
        current = (current as unknown[]).reduce(
          (acc, x) => step.fn(acc, x),
          step.init,
        )
        break
      case 'tap':
        step.fn(current)
        // current unchanged — tap is a side-effect only
        break
    }
  }
  return current
}

// ─── Builder ──────────────────────────────────────────────────────────────────

export interface TransformerBuilder<TIn, TOut> {
  /** Apply fn to each element. */
  map<TNext>(fn: (x: TOut extends (infer U)[] ? U : TOut) => TNext): TransformerBuilder<TIn, TNext[]>
  /** Keep elements matching predicate. */
  filter(fn: (x: TOut extends (infer U)[] ? U : TOut) => boolean): TransformerBuilder<TIn, TOut>
  /** Fold to single value. */
  reduce<TAcc>(fn: (acc: TAcc, x: TOut extends (infer U)[] ? U : TOut) => TAcc, init: TAcc): TransformerBuilder<TIn, TAcc>
  /** Side-effect on current pipeline value (receives full current array/value). */
  tap(fn: (current: TOut) => void): TransformerBuilder<TIn, TOut>
  /** Build — returns a function that applies the pipeline to an input array. */
  build(): (input: TIn[]) => TOut
}

function createBuilder<TIn, TOut>(steps: readonly Step[]): TransformerBuilder<TIn, TOut> {
  return {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    map(fn: (x: any) => unknown) {
      return createBuilder([...steps, { kind: 'map', fn }])
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    filter(fn: (x: any) => boolean) {
      return createBuilder([...steps, { kind: 'filter', fn }])
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    reduce(fn: (acc: any, x: any) => unknown, init: unknown) {
      return createBuilder([...steps, { kind: 'reduce', fn, init }])
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    tap(fn: (current: any) => void) {
      return createBuilder([...steps, { kind: 'tap', fn }])
    },
    build() {
      // Capture steps at build time — immutable snapshot
      const captured = [...steps]
      return (input: TIn[]) => applySteps(captured, input) as TOut
    },
  } as TransformerBuilder<TIn, TOut>
}

/**
 * transformer() → TransformerBuilder
 *
 * Creates an immutable pipeline builder. Chain .map(), .filter(), .reduce(),
 * .tap() operations and finalise with .build() to get a reusable function.
 *
 * @example
 * const t = transformer<number, number[]>().map(x => x * 2).filter(x => x > 4).build()
 * t([1, 2, 3]) // [6]
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function transformer<TIn = any, TOut = TIn[]>(): TransformerBuilder<TIn, TOut> {
  return createBuilder<TIn, TOut>([])
}

export default { transformer }
