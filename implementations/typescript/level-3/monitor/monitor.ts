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

/** The longest wait one JavaScript timer can hold (about 24.8 days). A longer one counts as this one:
 *  given to the timer as it is, it would fire after 1 ms. */
const MAX_TIMER_MS = 2147483647

type Unsubscribe = () => void

// ─── Types ────────────────────────────────────────────────────────────────────

/** Alert severity levels. */
export type Severity = 'info' | 'warn' | 'warning' | 'critical'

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
  /** Set when the probe failed: the reading counts as unhealthy. */
  readonly error?: Error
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

  // Set after a failed reading, cleared by the next good one: the status is critical meanwhile.
  let failed = false

  const remember = (reading: Reading): void => {
    readings.push(reading)
    while (readings.length > Math.max(0, windowSize)) readings.shift()
  }

  // Each start and each stop begins a new run. A polled reading that comes back from an earlier
  // run is not kept and tells no one (SCENARIOS S10: after stop, no new readings). Until 29 Nov
  // 2026 the first reading, taken at once by start, landed after an immediate stop.
  let run = 0
  const stale = (polled?: number): boolean => polled !== undefined && polled !== run

  const performCheck = async (polled?: number): Promise<Result<Reading, Error>> => {
    let value: unknown
    try {
      value = await probeFn()
    } catch (e) {
      if (stale(polled)) return errResult(e instanceof Error ? e : new Error(String(e)))
      // A failed probe counts as an unhealthy reading (until 29 Nov 2026 it was not kept and the
      // status did not change): kept in the history, the status critical until the next good one.
      const error = e instanceof Error ? e : new Error(String(e))
      failed = true
      remember({ value: undefined, timestamp: now(), error })
      events.emit('error', error)
      return errResult(error)
    }
    const reading: Reading = { value, timestamp: now() }
    if (stale(polled)) return okResult(reading)
    failed = false
    remember(reading)
    events.emit('reading', reading)

    for (const [name, threshold] of thresholdEntries) {
      // A check that throws says nothing about the value: its error is emitted and this threshold
      // stays exactly as it was, with no alert and no recovery; the thresholds after it are still
      // looked at. (6 Dec 2026: since 29 Nov it counted as not breached, so a threshold that was
      // breached "recovered" and the status improved, because the check itself had broken.)
      let breached = false
      try { breached = threshold.check(value) === true } catch (e) {
        events.emit('error', e instanceof Error ? e : new Error(String(e)))
        continue
      }
      const wasBreached = activeAlerts.get(name) ?? false

      if (breached && !wasBreached) {
        activeAlerts.set(name, true)
        // The first alert is never held back (until 29 Nov 2026 a clock that read less than the
        // cooldown held it back, as if an alert had been sent at time 0).
        const lastTime = lastAlertTime.get(name)
        if (lastTime === undefined || reading.timestamp - lastTime >= cooldownMs) {
          lastAlertTime.set(name, reading.timestamp)
          events.emit('alert', { name, severity: threshold.severity, reading })
        }
      } else if (!breached && wasBreached) {
        activeAlerts.set(name, false)
        events.emit('recovery', { name, severity: threshold.severity, reading })
      }
    }
    return okResult(reading)
  }

  return {
    start(): void {
      if (timer !== null) return
      const mine = ++run
      // The first reading is taken at once, as in Python and Go (until 29 Nov 2026 it came only
      // after a whole interval).
      performCheck(mine).catch(() => {})
      timer = setInterval(() => {
        performCheck(mine).catch(() => {})
      }, Math.min(intervalMs, MAX_TIMER_MS))
    },

    stop(): void {
      if (timer !== null) {
        clearInterval(timer)
        timer = null
        run++
      }
    },

    check: () => performCheck(),

    status(): MonitorStatus {
      let worst = failed ? 2 : 0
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
      // The last n; 0 or less gives none (until 29 Nov 2026 0 gave all of them, and -1 all but
      // the first).
      if (n === undefined) return [...readings]
      return n > 0 ? readings.slice(-n) : []
    },

    on<E extends MonitorEventName>(event: E, fn: (payload: MonitorEventMap[E]) => void): Unsubscribe {
      return events.on(event, fn as (data: unknown) => void)
    },
  }
}

export default { monitor }
