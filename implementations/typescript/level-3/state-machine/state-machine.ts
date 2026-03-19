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

const cloneContext = <C extends Context>(ctx: C): C =>
  JSON.parse(JSON.stringify(ctx)) as C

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
): Machine<C> {
  if (!config.states[config.initial]) {
    throw new Error(`Initial state '${config.initial}' is not defined in states`)
  }

  let currentState = config.initial
  let currentContext: C = config.context ? cloneContext(config.context) : ({} as C)

  const initialState = config.initial
  const initialContext: C = config.context ? cloneContext(config.context) : ({} as C)

  const events = createEmitter()

  return {
    send(event: string, payload?: unknown): Result<string, Error> {
      const stateConf = config.states[currentState]
      if (!stateConf) {
        return err(new Error(`State '${currentState}' is not defined`))
      }

      const raw = stateConf.on?.[event]
      if (raw === undefined) {
        return err(new Error(`No transition for event '${event}' in state '${currentState}'`))
      }

      const transition = resolveTransition(raw)

      if (transition.guard && !transition.guard(currentContext, payload ?? null)) {
        return err(new Error(`Guard rejected event '${event}' in state '${currentState}'`))
      }

      if (!config.states[transition.target]) {
        return err(new Error(`Target state '${transition.target}' is not defined`))
      }

      const fromState = currentState
      const toState = transition.target

      stateConf.exit?.(currentContext)
      transition.action?.(currentContext, payload ?? null)
      currentState = toState
      config.states[toState].entry?.(currentContext)
      events.emit('transition', { from: fromState, to: toState, event })

      return ok(currentState)
    },

    state: () => currentState,

    context: () => cloneContext(currentContext),

    matches: (state: string) => currentState === state,

    can(event: string, payload?: unknown): boolean {
      const stateConf = config.states[currentState]
      const raw = stateConf?.on?.[event]
      if (raw === undefined) return false
      const transition = resolveTransition(raw as TransitionTarget<C>)
      if (transition.guard) {
        try { return transition.guard(currentContext, payload ?? null) } catch { return false }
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
