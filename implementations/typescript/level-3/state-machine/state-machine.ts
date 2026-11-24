/**
 * state-machine — Level 3 Primitive
 *
 * Manage explicit state transitions with guards, actions, and entry/exit effects.
 * Only defined transitions are allowed -- invalid events return error Result.
 * Emits 'transition' events with { from, to, event }.
 *
 * Composes from:
 *   - Level-2 result (Result type)
 *   - Level-2 emitter (event system)
 */

import { type Result, ok, err } from '../../level-2/result/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'

// ─── Config types ─────────────────────────────────────────────────────────────

/** Context object: mutable extended state. */
export type Context = Record<string, unknown>

/** A transition target -- either a state name or a descriptor with guard/action. */
export type TransitionTarget<C extends Context = Context, P = unknown> =
  | string
  | {
      readonly target: string
      readonly guard?: (context: C, payload: P) => boolean
      readonly action?: (context: C, payload: P) => void
    }

/** Configuration for a single state. */
export interface StateConfig<C extends Context = Context> {
  readonly on?: Readonly<Record<string, TransitionTarget<C>>>
  readonly entry?: (context: C) => void
  readonly exit?: (context: C) => void
}

/** Configuration for the entire machine. */
export interface MachineConfig<C extends Context = Context> {
  readonly initial: string
  readonly states: Readonly<Record<string, StateConfig<C>>>
  readonly context?: C
}

// ─── Machine ──────────────────────────────────────────────────────────────────

/** Payload emitted on transition. */
export interface TransitionEvent<C extends Context = Context> {
  readonly from: string
  readonly to: string
  readonly event: string
}

/** The state machine handle. */
export interface Machine<C extends Context = Context> {
  /** Send an event, optionally with a payload. */
  send(event: string, payload?: unknown): Result<string, Error>
  /** Current state name. */
  state(): string
  /** Current context (defensive copy). */
  context(): C
  /** True if machine is in the given state. */
  matches(state: string): boolean
  /** True if the event can fire (transition exists AND guard passes). */
  can(event: string, payload?: unknown): boolean
  /** Listen to 'transition' events. */
  on(event: 'transition', handler: (data: TransitionEvent<C>) => void): () => void
  /** Reset to initial state and context. */
  reset(): void
  /** Serialise to a plain object. */
  toJSON(): { state: string; context: C }
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function resolveTransition<C extends Context>(
  raw: TransitionTarget<C>,
): { target: string; guard?: (ctx: C, payload: unknown) => boolean; action?: (ctx: C, payload: unknown) => void } {
  if (typeof raw === 'string') return { target: raw }
  return raw as { target: string; guard?: (ctx: C, payload: unknown) => boolean; action?: (ctx: C, payload: unknown) => void }
}

/**
 * A copy of the context that shares nothing with the original. Dates, NaN, maps and sets are
 * kept as they are. A context holding something that cannot be copied this way (a function)
 * falls back to a JSON copy.
 */
const cloneContext = <C extends Context>(ctx: C): C => {
  try {
    return structuredClone(ctx)
  } catch {
    return JSON.parse(JSON.stringify(ctx)) as C
  }
}

/** A key the object itself has. `toString` and `constructor` are not states or events. */
const own = <T>(obj: Readonly<Record<string, T>> | undefined, key: string): T | undefined =>
  obj !== undefined && Object.prototype.hasOwnProperty.call(obj, key) ? obj[key] : undefined

/** What `toJSON()` gives, and what a machine can be resumed from. */
export interface SavedMachine<C extends Context = Context> {
  readonly state: string
  readonly context?: C
}

// ─── Implementation ───────────────────────────────────────────────────────────

/**
 * Create a finite state machine with guards, actions, and transition events.
 *
 * @example
 * const machine = stateMachine({
 *   initial: 'idle',
 *   states: {
 *     idle: { on: { START: 'running' } },
 *     running: { on: { STOP: 'idle' } },
 *   },
 * })
 * machine.send('START') // Ok('running')
 */
export function stateMachine<C extends Context = Context>(
  config: MachineConfig<C>,
  saved?: SavedMachine<C>,
): Machine<C> {
  if (!own(config.states, config.initial)) {
    throw new Error(`Initial state '${config.initial}' is not defined in states`)
  }
  if (saved !== undefined && !own(config.states, saved.state)) {
    throw new Error(`Saved state '${saved.state}' is not defined in states`)
  }
  // Resumed from what toJSON() gave: the saved state and context. reset() still goes back to
  // the configuration's own start.
  let currentState = saved?.state ?? config.initial
  let currentContext: C = saved?.context !== undefined
    ? cloneContext(saved.context)
    : config.context ? cloneContext(config.context) : ({} as C)

  const initialState = config.initial
  const initialContext: C = config.context ? cloneContext(config.context) : ({} as C)

  const events = createEmitter()

  return {
    send(event: string, payload?: unknown): Result<string, Error> {
      const stateConf = own(config.states, currentState)
      if (!stateConf) {
        return err(new Error(`State '${currentState}' is not defined`))
      }
      const raw = own(stateConf.on, event)
      if (raw === undefined) {
        return err(new Error(`No transition for event '${event}' in state '${currentState}'`))
      }
      const transition = resolveTransition(raw)
      const targetConf = own(config.states, transition.target)
      if (!targetConf) {
        return err(new Error(`Target state '${transition.target}' is not defined`))
      }
      let passes = true
      if (transition.guard) {
        try {
          passes = Boolean(transition.guard(currentContext, payload ?? null))
        } catch (error) {
          return err(new Error(`Guard for event '${event}' failed: ${error instanceof Error ? error.message : String(error)}`))
        }
      }
      if (!passes) {
        return err(new Error(`Guard rejected event '${event}' in state '${currentState}'`))
      }

      const fromState = currentState
      const toState = transition.target
      // A move happens whole or not at all. If leaving, the action or entering fails, the
      // machine is put back as it was, context included, and the failure comes back as an error.
      // What an effect already did to the outside world cannot be undone.
      const before = cloneContext(currentContext)
      try {
        stateConf.exit?.(currentContext)
        transition.action?.(currentContext, payload ?? null)
        currentState = toState
        targetConf.entry?.(currentContext)
      } catch (error) {
        currentState = fromState
        currentContext = before
        return err(error instanceof Error ? error : new Error(String(error)))
      }

      events.emit('transition', { from: fromState, to: toState, event })
      return ok(currentState)
    },

    state: () => currentState,

    context: () => cloneContext(currentContext),

    matches: (state: string) => currentState === state,

    can(event: string, payload?: unknown): boolean {
      const raw = own(own(config.states, currentState)?.on, event)
      if (raw === undefined) return false
      const transition = resolveTransition(raw as TransitionTarget<C>)
      // The same questions send asks, so the two never disagree.
      if (!own(config.states, transition.target)) return false
      if (transition.guard) {
        try { return Boolean(transition.guard(currentContext, payload ?? null)) } catch { return false }
      }
      return true
    },

    on(event: 'transition', handler: (data: TransitionEvent<C>) => void): () => void {
      return events.on(event, handler as (data: unknown) => void)
    },

    reset(): void {
      currentState = initialState
      currentContext = cloneContext(initialContext)
    },

    toJSON: () => ({ state: currentState, context: cloneContext(currentContext) }),
  }
}

export default { stateMachine }
