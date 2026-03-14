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
 *   - Inline Result<T,E> type
 *   - Inline event emitter
 */

import { matcher } from '../../level-2/matcher/index'
import { Result, ok, err } from '../../level-2/result/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'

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
  /** Current context (returns a defensive copy). */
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

/** Create a finite state machine with guards, actions, and transition events. */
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

  const events = createEmitter()

  // Cache event matchers per state to avoid rebuilding on every send()
  const matcherCache = new Map<string, ReturnType<ReturnType<typeof matcher<string, TransitionTarget<C>>>['build']>>()

  function getEventMatcher(stateName: string) {
    let cached = matcherCache.get(stateName)
    if (cached) return cached

    const stateConf = config.states[stateName]
    const stateEvents = stateConf?.on ?? {}

    let m = matcher<string, TransitionTarget<C>>()
    for (const [eventName, target] of Object.entries(stateEvents)) {
      m = m.when(eventName, () => target)
    }
    cached = m.build()
    matcherCache.set(stateName, cached)
    return cached
  }

  return {
    send(event: string, payload?: unknown): Result<string, Error> {
      const stateConf = config.states[currentState]
      if (!stateConf) {
        return err(new Error(`State '${currentState}' is not defined`))
      }

      // Look up the transition using cached L2 matcher
      const eventMatcher = getEventMatcher(currentState)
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

      // Check guard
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
      events.emit('transition', { from: fromState, to: toState, event })

      return ok(currentState)
    },

    state(): string {
      return currentState
    },

    context(): C {
      // Return a defensive copy so callers cannot mutate internal state
      return JSON.parse(JSON.stringify(currentContext)) as C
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
      return events.on(event, handler as (data: unknown) => void)
    },

    reset(): void {
      currentState = initialState
      currentContext = JSON.parse(JSON.stringify(initialContext)) as C
    },

    toJSON(): { state: string; context: C } {
      return { state: currentState, context: JSON.parse(JSON.stringify(currentContext)) as C }
    },
  }
}

export default { stateMachine }
