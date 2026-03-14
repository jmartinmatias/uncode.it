/**
 * monitor — Level 3 Primitive
 * Observe a system, detect anomalies, trigger alerts.
 *
 * Polls a probe function at a configurable interval, checks thresholds on
 * each reading, emits events for alerts and recoveries, respects cooldowns
 * to prevent alert storms, and maintains a sliding window of readings.
 *
 * Events: 'reading', 'alert', 'recovery', 'error'
 */

// ─── Result type (inline) ─────────────────────────────────────────────────────

export type Ok<T> = { readonly ok: true; readonly value: T }
export type Err<E> = { readonly ok: false; readonly error: E }
export type Result<T, E = Error> = Ok<T> | Err<E>

function okResult<T>(value: T): Ok<T> { return { ok: true, value } }
function errResult<E>(error: E): Err<E> { return { ok: false, error } }

// ─── Inline event emitter ─────────────────────────────────────────────────────

type Unsubscribe = () => void

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Handler = (...args: any[]) => void

class EventEmitter {
  private readonly _listeners: Map<string, Set<Handler>> = new Map()

  on(event: string, handler: Handler): Unsubscribe {
    if (!this._listeners.has(event)) {
      this._listeners.set(event, new Set())
    }
    this._listeners.get(event)!.add(handler)
    return () => {
      this._listeners.get(event)?.delete(handler)
    }
  }

  emit(event: string, ...args: unknown[]): void {
    const handlers = this._listeners.get(event)
    if (handlers) {
      for (const handler of handlers) {
        try { handler(...args) } catch { /* swallow listener errors */ }
      }
    }
  }

  off(event: string, handler?: Handler): void {
    if (handler === undefined) {
      this._listeners.delete(event)
    } else {
      this._listeners.get(event)?.delete(handler)
    }
  }
}

// ─── Types ────────────────────────────────────────────────────────────────────

export type Severity = 'warning' | 'critical'

export interface Threshold {
  check: (reading: unknown) => boolean
  severity: Severity
}

export interface MonitorOptions {
  intervalMs?: number
  thresholds?: Record<string, Threshold>
  windowSize?: number
  cooldownMs?: number
}

export interface Reading {
  value: unknown
  timestamp: number
}

// ─── Typed event payloads ────────────────────────────────────────────────────

export interface AlertPayload {
  name: string
  severity: Severity
  reading: Reading
}

export interface RecoveryPayload {
  name: string
  severity: Severity
  reading: Reading
}

export interface MonitorEventMap {
  reading: Reading
  alert: AlertPayload
  recovery: RecoveryPayload
  error: Error
}

type MonitorEventName = keyof MonitorEventMap

export type MonitorStatus = 'healthy' | 'degraded' | 'critical'

export interface Monitor {
  start(): void
  stop(): void
  check(): Promise<Result<Reading>>
  status(): MonitorStatus
  history(n?: number): Reading[]
  on<E extends MonitorEventName>(event: E, fn: (payload: MonitorEventMap[E]) => void): Unsubscribe
}

// ─── Implementation ───────────────────────────────────────────────────────────

function createMonitor(
  probeFn: () => unknown | Promise<unknown>,
  options: MonitorOptions = {},
): Monitor {
  const {
    intervalMs = 5000,
    thresholds = {},
    windowSize = 100,
    cooldownMs = 60_000,
  } = options

  const emitter = new EventEmitter()
  const _history: Reading[] = []
  let _timer: ReturnType<typeof setInterval> | null = null

  // Track which thresholds are currently breached (for recovery detection)
  const _activeAlerts: Map<string, boolean> = new Map()
  // Track last alert time per threshold (for cooldown)
  const _lastAlertTime: Map<string, number> = new Map()

  // Severity ordering for status()
  const severityRank: Record<string, number> = {
    healthy: 0,
    warning: 1,
    degraded: 1,
    critical: 2,
  }

  function rankOf(sev: string): number {
    return severityRank[sev] ?? 1
  }

  async function performCheck(): Promise<Result<Reading>> {
    try {
      const value = await probeFn()
      const reading: Reading = { value, timestamp: Date.now() }

      // Add to sliding window history
      _history.push(reading)
      if (_history.length > windowSize) {
        _history.shift()
      }

      emitter.emit('reading', reading)

      // Evaluate thresholds
      for (const [name, threshold] of Object.entries(thresholds)) {
        const breached = threshold.check(value)
        const wasBreached = _activeAlerts.get(name) ?? false

        if (breached && !wasBreached) {
          // New alert
          const now = Date.now()
          const lastAlert = _lastAlertTime.get(name) ?? 0
          if (now - lastAlert >= cooldownMs) {
            _activeAlerts.set(name, true)
            _lastAlertTime.set(name, now)
            emitter.emit('alert', { name, severity: threshold.severity, reading })
          } else {
            // Within cooldown — still mark as active but don't re-emit
            _activeAlerts.set(name, true)
          }
        } else if (!breached && wasBreached) {
          // Recovery
          _activeAlerts.set(name, false)
          emitter.emit('recovery', { name, severity: threshold.severity, reading })
        }
      }

      return okResult(reading)
    } catch (e) {
      const error = e instanceof Error ? e : new Error(String(e))
      emitter.emit('error', error)
      return errResult(error)
    }
  }

  return {
    start(): void {
      if (_timer !== null) return // already running
      _timer = setInterval(() => {
        performCheck().catch(() => { /* errors emitted via event */ })
      }, intervalMs)
    },

    stop(): void {
      if (_timer !== null) {
        clearInterval(_timer)
        _timer = null
      }
    },

    async check(): Promise<Result<Reading>> {
      return performCheck()
    },

    status(): MonitorStatus {
      // Find the worst currently active threshold severity
      let worst = 0
      let worstStatus: MonitorStatus = 'healthy'

      for (const [name, active] of _activeAlerts.entries()) {
        if (active) {
          const threshold = thresholds[name]
          if (threshold) {
            const rank = rankOf(threshold.severity)
            if (rank > worst) {
              worst = rank
              worstStatus = rank >= 2 ? 'critical' : 'degraded'
            }
          }
        }
      }

      return worstStatus
    },

    history(n?: number): Reading[] {
      if (n === undefined) return [..._history]
      return _history.slice(-n)
    },

    on<E extends MonitorEventName>(event: E, fn: (payload: MonitorEventMap[E]) => void): Unsubscribe {
      return emitter.on(event, fn as Handler)
    },
  }
}

// ─── Factory ──────────────────────────────────────────────────────────────────

/**
 * monitor(probeFn, options?) → Monitor
 *
 * Create a monitor that polls probeFn at intervalMs, checks thresholds,
 * emits events, and maintains a history of readings.
 *
 * @example
 * const mon = monitor(() => Math.random(), {
 *   intervalMs: 1000,
 *   thresholds: {
 *     high: { check: v => v > 0.9, severity: 'critical' }
 *   }
 * })
 * mon.on('alert', ({ name, severity }) => console.log(`Alert: ${name} (${severity})`))
 * mon.start()
 */
export function monitor(
  probeFn: () => unknown | Promise<unknown>,
  options?: MonitorOptions,
): Monitor {
  return createMonitor(probeFn, options)
}

export default { monitor }
