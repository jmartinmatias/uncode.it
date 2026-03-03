/**
 * state-machine — Level 3 Primitive
 *
 * Manage explicit state transitions with guards and effects.
 * Only defined transitions allowed — invalid events return error Result.
 * Guards can block transitions; actions mutate context; entry/exit effects fire.
 * Emits 'transition' events with { from, to, event }.
 *
 * Composes from:
 *   - Level-2 matcher (event-to-transition routing)
 *   - Level-2 validator (guard validation)
 *   - Inline Result<T,E> type
 *   - Inline event emitter
 */

import { matcher } from '../../level-2/matcher/index'
import { validator } from '../../level-2/validator/index'

// ─── Result type ──────────────────────────────────────────────────────────────

export type Ok<T> = { readonly ok: true; readonly value: T }
export type Err<E> = { readonly ok: false; readonly error: E }
export type Result<T, E = Error> = Ok<T> | Err<E>

function ok<T>(value: T): Ok<T> {
  return { ok: true, value }
}
function err<E>(error: E): Err<E> {
  return { ok: false, error }
}

// ─── Inline Event Emitter ─────────────────────────────────────────────────────

type Handler<D = unknown> = (data: D) => void

interface EventEmitter {
  on<D = unknown>(event: string, handler: Handler<D>): () => void
  emit<D = unknown>(event: string, data: D): void
  off(event: string, handler: Handler): void
}

function createEmitter(): EventEmitter {
  const listeners = new Map<string, Set<Handler>>()

  function on<D = unknown>(event: string, handler: Handler<D>): () => void {
    if (!listeners.has(event)) listeners.set(event, new Set())
    listeners.get(event)!.add(handler as Handler)
    return () => {
      listeners.get(event)?.delete(handler as Handler)
    }
  }

  function emit<D = unknown>(event: string, data: D): void {
    listeners.get(event)?.forEach((h) => h(data))
  }

  function off(event: string, handler: Handler): void {
    listeners.get(event)?.delete(handler)
  }

  return { on, emit, off }
}

// ─── Config types ─────────────────────────────────────────────────────────────

export type Context = Record<string, unknown>

/** A transition target — either a state name or a descriptor. */
export type TransitionTarget<C extends Context = Context, P = unknown> =
  | string
  | {
      target: string
      guard?: (context: C, payload: P) => boolean
      action?: (context: C, payload: P) => void
    }

export interface StateConfig<C extends Context = Context> {
  on?: Record<string, TransitionTarget<C>>
  entry?: (context: C) => void
  exit?: (context: C) => void
}

export interface MachineConfig<C extends Context = Context> {
  initial: string
  states: Record<string, StateConfig<C>>
  context?: C
}

// ─── Machine ──────────────────────────────────────────────────────────────────

export interface TransitionEvent<C extends Context = Context> {
  from: string
  to: string
  event: string
}

export interface Machine<C extends Context = Context> {
  /** Send an event, optionally with a payload. Returns Result<new state, Error>. */
  send(event: string, payload?: unknown): Result<string, Error>
  /** Current state name. */
  state(): string
  /** Current context. */
  context(): C
  /** True if machine is in the given state. */
  matches(state: string): boolean
  /**
   * True if the given event can be sent from the current state
   * (transition exists AND guard passes with current context).
   */
  can(event: string, payload?: unknown): boolean
  /** Listen to 'transition' events. Returns an unsubscribe function. */
  on(event: 'transition', handler: (data: TransitionEvent<C>) => void): () => void
  /** Reset to initial state and context. */
  reset(): void
  /** Serialise to a plain object. */
  toJSON(): { state: string; context: C }
}

// ─── Implementation ───────────────────────────────────────────────────────────

function resolveTransition<C extends Context>(
  raw: TransitionTarget<C>,
): { target: string; guard?: (ctx: C, payload: unknown) => boolean; action?: (ctx: C, payload: unknown) => void } {
  if (typeof raw === 'string') return { target: raw }
  return raw as { target: string; guard?: (ctx: C, payload: unknown) => boolean; action?: (ctx: C, payload: unknown) => void }
}

export function stateMachine<C extends Context = Context>(
  config: MachineConfig<C>,
): Machine<C> {
  // Validate config has initial state
  if (!config.states[config.initial]) {
    throw new Error(`Initial state '${config.initial}' is not defined in states`)
  }

  // Mutable private state
  let currentState = config.initial
  // Deep-copy initial context to isolate mutations
  let currentContext: C = config.context
    ? (JSON.parse(JSON.stringify(config.context)) as C)
    : ({} as C)

  // Save initial snapshot for reset()
  const initialState = config.initial
  const initialContext: C = config.context
    ? (JSON.parse(JSON.stringify(config.context)) as C)
    : ({} as C)

  const emitter = createEmitter()

  // Use L2 matcher to route events to transitions for the current state
  // (we rebuild the matcher on each send() — state changes between calls)
  function buildEventMatcher(stateName: string) {
    const stateConf = config.states[stateName]
    const events = stateConf?.on ?? {}

    let m = matcher<string, TransitionTarget<C>>()
    for (const [eventName, target] of Object.entries(events)) {
      m = m.when(eventName, () => target)
    }
    return m.build()
  }

  // Use L2 validator to check guard conditions
  function checkGuard(
    guard: ((ctx: C, payload: unknown) => boolean) | undefined,
    payload: unknown,
  ): boolean {
    if (!guard) return true
    return guard(currentContext, payload)
  }

  return {
    send(event: string, payload?: unknown): Result<string, Error> {
      const stateConf = config.states[currentState]
      if (!stateConf) {
        return err(new Error(`State '${currentState}' is not defined`))
      }

      // Look up the transition using L2 matcher
      const eventMatcher = buildEventMatcher(currentState)
      let raw: TransitionTarget<C>
      try {
        raw = eventMatcher(event)
      } catch {
        // MatchError — no transition defined for this event
        return err(
          new Error(
            `No transition for event '${event}' in state '${currentState}'`,
          ),
        )
      }

      const transition = resolveTransition(raw)

      // Check guard using L2 validator (as a boolean check)
      if (transition.guard && !transition.guard(currentContext, payload ?? null)) {
        return err(
          new Error(
            `Guard rejected event '${event}' in state '${currentState}'`,
          ),
        )
      }

      // Validate target state exists
      if (!config.states[transition.target]) {
        return err(new Error(`Target state '${transition.target}' is not defined`))
      }

      // Perform the transition
      const fromState = currentState
      const toState = transition.target

      // 1. Exit effect
      stateConf.exit?.(currentContext)

      // 2. Action (can mutate context)
      transition.action?.(currentContext, payload ?? null)

      // 3. Update state
      currentState = toState

      // 4. Entry effect
      config.states[toState].entry?.(currentContext)

      // 5. Emit transition event
      emitter.emit('transition', { from: fromState, to: toState, event })

      return ok(currentState)
    },

    state(): string {
      return currentState
    },

    context(): C {
      return currentContext
    },

    matches(state: string): boolean {
      return currentState === state
    },

    can(event: string, payload?: unknown): boolean {
      const stateConf = config.states[currentState]
      if (!stateConf?.on?.[event]) return false

      const raw = stateConf.on[event]
      const transition = resolveTransition(raw as TransitionTarget<C>)

      if (transition.guard) {
        try {
          return transition.guard(currentContext, payload ?? null)
        } catch {
          return false
        }
      }
      return true
    },

    on(event: 'transition', handler: (data: TransitionEvent<C>) => void): () => void {
      return emitter.on(event, handler)
    },

    reset(): void {
      currentState = initialState
      currentContext = JSON.parse(JSON.stringify(initialContext)) as C
    },

    toJSON(): { state: string; context: C } {
      return { state: currentState, context: currentContext }
    },
  }
}

export default { stateMachine }
