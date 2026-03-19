/**
 * monitor — Level 3 Primitive
 * Observe a system, detect anomalies, trigger alerts.
 *
 * Polls a probe function at a configurable interval, checks thresholds on
 * each reading, emits events for alerts and recoveries, and respects cooldowns
 * to prevent alert storms.
 *
 * Events: 'reading', 'alert', 'recovery', 'error'
 *
 * Composes from:
 *   - Level-2 result (Result type)
 *   - Level-2 emitter (event system)
 */

import { type Result, ok as okResult, err as errResult } from '../../level-2/result/index'
import { emitter as createL2Emitter } from '../../level-2/emitter/index'

type Unsubscribe = () => void

// ─── Types ────────────────────────────────────────────────────────────────────

/** Alert severity levels. */
export type Severity = 'warning' | 'critical'

/** A threshold definition. */
export interface Threshold {
  readonly check: (reading: unknown) => boolean
  readonly severity: Severity
}

/** Configuration for monitor creation. */
export interface MonitorOptions {
  readonly intervalMs?: number
  readonly thresholds?: Readonly<Record<string, Threshold>>
  readonly windowSize?: number
  readonly cooldownMs?: number
  /** Injectable clock for testability. */
  readonly now?: () => number
}

/** A single probe reading. */
export interface Reading {
  readonly value: unknown
  readonly timestamp: number
}

// ─── Event payloads ──────────────────────────────────────────────────────────

/** Payload emitted on threshold breach. */
export interface AlertPayload {
  readonly name: string
  readonly severity: Severity
  readonly reading: Reading
}

/** Payload emitted on recovery. */
export interface RecoveryPayload {
  readonly name: string
  readonly severity: Severity
  readonly reading: Reading
}

/** Map of event names to payload types. */
export interface MonitorEventMap {
  reading: Reading
  alert: AlertPayload
  recovery: RecoveryPayload
  error: Error
}

type MonitorEventName = keyof MonitorEventMap

/** Overall monitor health status. */
export type MonitorStatus = 'healthy' | 'degraded' | 'critical'

/** The monitor handle. */
export interface Monitor {
  /** Start polling. */
  start(): void
  /** Stop polling. */
  stop(): void
  /** Manual one-shot check. */
  check(): Promise<Result<Reading, Error>>
  /** Current health status based on active threshold breaches. */
  status(): MonitorStatus
  /** Recent readings (last n, or all if n omitted). */
  history(n?: number): Reading[]
  /** Subscribe to events. Returns an unsubscribe function. */
  on<E extends MonitorEventName>(event: E, fn: (payload: MonitorEventMap[E]) => void): Unsubscribe
}

// ─── Implementation ───────────────────────────────────────────────────────────

const SEVERITY_RANK: Readonly<Record<string, number>> = { healthy: 0, warning: 1, degraded: 1, critical: 2 }

/**
 * Create a monitor that polls `probeFn` and checks thresholds.
 *
 * @example
 * const mon = monitor(() => getCpuUsage(), {
 *   intervalMs: 1000,
 *   thresholds: { high: { check: v => (v as number) > 90, severity: 'critical' } },
 * })
 * mon.on('alert', ({ name }) => console.log(`Alert: ${name}`))
 * mon.start()
 */
export function monitor(
  probeFn: () => unknown | Promise<unknown>,
  options: MonitorOptions = {},
): Monitor {
  const {
    intervalMs = 5000,
    thresholds = {},
    windowSize = 100,
    cooldownMs = 60_000,
    now = Date.now,
  } = options

  const events = createL2Emitter()
  const readings: Reading[] = []
  let timer: ReturnType<typeof setInterval> | null = null

  const activeAlerts = new Map<string, boolean>()
  const lastAlertTime = new Map<string, number>()

  const thresholdEntries = Object.entries(thresholds)

  const performCheck = async (): Promise<Result<Reading, Error>> => {
    try {
      const value = await probeFn()
      const reading: Reading = { value, timestamp: now() }

      readings.push(reading)
      if (readings.length > windowSize) readings.shift()

      events.emit('reading', reading)

      for (const [name, threshold] of thresholdEntries) {
        const breached = threshold.check(value)
        const wasBreached = activeAlerts.get(name) ?? false

        if (breached && !wasBreached) {
          const currentTime = now()
          const lastTime = lastAlertTime.get(name) ?? 0
          activeAlerts.set(name, true)
          if (currentTime - lastTime >= cooldownMs) {
            lastAlertTime.set(name, currentTime)
            events.emit('alert', { name, severity: threshold.severity, reading })
          }
        } else if (!breached && wasBreached) {
          activeAlerts.set(name, false)
          events.emit('recovery', { name, severity: threshold.severity, reading })
        }
      }

      return okResult(reading)
    } catch (e) {
      const error = e instanceof Error ? e : new Error(String(e))
      events.emit('error', error)
      return errResult(error)
    }
  }

  return {
    start(): void {
      if (timer !== null) return
      timer = setInterval(() => {
        performCheck().catch(() => {})
      }, intervalMs)
    },

    stop(): void {
      if (timer !== null) {
        clearInterval(timer)
        timer = null
      }
    },

    check: () => performCheck(),

    status(): MonitorStatus {
      let worst = 0
      for (const [name, active] of activeAlerts) {
        if (!active) continue
        const threshold = thresholds[name]
        if (threshold) {
          const rank = SEVERITY_RANK[threshold.severity] ?? 1
          if (rank > worst) worst = rank
        }
      }
      return worst >= 2 ? 'critical' : worst >= 1 ? 'degraded' : 'healthy'
    },

    history(n?: number): Reading[] {
      return n === undefined ? [...readings] : readings.slice(-n)
    },

    on<E extends MonitorEventName>(event: E, fn: (payload: MonitorEventMap[E]) => void): Unsubscribe {
      return events.on(event, fn as (data: unknown) => void)
    },
  }
}

export default { monitor }
