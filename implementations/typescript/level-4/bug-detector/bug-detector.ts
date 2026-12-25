/**
 * bug-detector -- Level 4 Organ
 * Observe a running process in real-time, detect anomalous behavior,
 * and immediately flash an alert.  The "immune system" of a software organism.
 *
 * Composes from:
 *   L3: monitor, pipeline, state-machine
 *   L2: result, validator, emitter, circuit-breaker
 */

import { monitor as createMonitor, type Monitor } from '../../level-3/monitor/monitor'
import { stateMachine, type Machine } from '../../level-3/state-machine/state-machine'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'

/** The longest wait one JavaScript timer can hold (about 24.8 days). A longer one counts as this one:
 *  given to the timer as it is, it would fire after 1 ms. */
const MAX_TIMER_MS = 2147483647

// ---- Types ---------------------------------------------------------------

export type Severity = 'info' | 'warn' | 'critical'
export type HealthState = 'healthy' | 'degraded' | 'critical' | 'dead'

export interface ProbeResult {
  value: unknown
  responseMs: number
  error?: Error
  timestamp: number
  metadata?: Record<string, unknown>
}

export interface DetectionRule {
  name: string
  check: (reading: ProbeResult) => boolean
  severity: Severity
  consecutive?: number
  window?: { size: number; threshold: number }
}

export interface Alert {
  rule: string
  severity: Severity
  reading: ProbeResult
  history: ProbeResult[]
  timestamp: number
  process: string
  state: HealthState
  message: string
}

export type ProcessTarget =
  | { type: 'function'; fn: () => unknown | Promise<unknown> }
  | { type: 'http'; url: string; probe?: () => ProbeResult | Promise<ProbeResult> }
  | { type: 'process'; pid: number; probe?: () => ProbeResult | Promise<ProbeResult> }
  | { type: 'stream'; source: { read: () => unknown | Promise<unknown> } }
  | { type: 'custom'; probe: () => ProbeResult | Promise<ProbeResult> }

export interface BugDetectorOptions {
  intervalMs?: number
  cooldownMs?: number
  maxHistory?: number
  circuitBreaker?: {
    threshold: number
    resetMs: number
  }
  onStateChange?: (from: HealthState, to: HealthState) => void
  onRecovery?: (alert: Alert) => void
  /** The clock, in ms (added 29 Nov 2026). */
  now?: () => number
  /** Clean readings in a row before the health is healthy again, 3 by default (added 29 Nov 2026;
   * it was 3, fixed. The default was then made 1 as in Python and Go; on 6 Dec 2026 all three went
   * to 3: the spec says "for N consecutive readings", and one clean reading is not yet a recovery). */
  recoveryReadings?: number
}

export interface BugDetectorEventMap {
  [key: string]: unknown
  probe: ProbeResult
  anomaly: { rule: string; reading: ProbeResult }
  alert: Alert
  recovery: Alert
  stateChange: { from: HealthState; to: HealthState }
  circuitOpen: void
  error: Error
}

type BugDetectorEvent = keyof BugDetectorEventMap

type Unsubscribe = () => void

export interface BugDetector {
  start(): void
  stop(): void
  check(): Promise<ProbeResult>
  state(): HealthState
  history(n?: number): ProbeResult[]
  addRule(rule: DetectionRule): void
  removeRule(name: string): void
  on<E extends BugDetectorEvent>(event: E, fn: (payload: BugDetectorEventMap[E]) => void): Unsubscribe
}

// ---- Helpers -------------------------------------------------------------

function targetIdentifier(target: ProcessTarget): string {
  switch (target.type) {
    case 'function': return 'function:probe'
    case 'http': return `http:${target.url}`
    case 'process': return `process:${target.pid}`
    case 'stream': return 'stream:source'
    case 'custom': return 'custom:probe'
  }
}

// ---- Implementation ------------------------------------------------------

/** Create a bug detector with probes, detection rules, health states, and alerts. */
export function bugDetector(
  target: ProcessTarget,
  rules: DetectionRule[],
  alertFn: (alert: Alert) => void,
  options: BugDetectorOptions = {},
): BugDetector {
  const {
    intervalMs = 5000,
    cooldownMs = 60_000,
    maxHistory = 100,
    circuitBreaker: cbOptions,
    onStateChange,
    onRecovery,
    now: clock = Date.now,
    recoveryReadings = 3,
  } = options

  const cbThreshold = cbOptions?.threshold ?? 10
  const cbResetMs = cbOptions?.resetMs ?? 300_000

  const processId = targetIdentifier(target)
  const emitterInst = createEmitter<BugDetectorEventMap>()
  const _rules: DetectionRule[] = [...rules]
  const _history: ProbeResult[] = []

  // Per-rule tracking
  const _consecutiveCounts = new Map<string, number>()   // consecutive anomaly count
  const _windowReadings = new Map<string, boolean[]>()    // sliding window of pass/fail
  const _activeAlerts = new Map<string, boolean>()        // is rule currently in alert?
  const _lastAlertTime = new Map<string, number>()        // cooldown tracking
  // Count of consecutive clean readings (all rules pass) for recovery
  let _consecutiveClean = 0

  // Consecutive probe failures for circuit breaker
  let _consecutiveProbeFailures = 0

  // Health state machine (L3)
  const healthMachine: Machine = stateMachine({
    initial: 'healthy',
    states: {
      healthy: {
        on: {
          WARN: 'degraded',
          CRITICAL: 'critical',
          DEAD: 'dead',
        },
      },
      degraded: {
        on: {
          CRITICAL: 'critical',
          RECOVER: 'healthy',
          DEAD: 'dead',
        },
      },
      critical: {
        on: {
          DOWNGRADE: 'degraded',
          RECOVER: 'healthy',
          DEAD: 'dead',
        },
      },
      dead: {
        on: {
          REVIVE: 'healthy',
        },
      },
    },
  })
  // The machine above takes these events from each state to the health asked for.
  const EVENTS: Record<string, string> = {
    'healthy>degraded': 'WARN', 'healthy>critical': 'CRITICAL', 'degraded>critical': 'CRITICAL',
    'degraded>healthy': 'RECOVER', 'critical>degraded': 'DOWNGRADE', 'critical>healthy': 'RECOVER',
    'dead>healthy': 'REVIVE',
  }
  function setHealth(to: HealthState): void {
    const from = healthMachine.state() as HealthState
    if (from !== to) transitionHealth(to === 'dead' ? 'DEAD' : EVENTS[`${from}>${to}`]!)
  }

  // Build the probe function based on target type
  function buildProbeFn(): () => Promise<ProbeResult> {
    switch (target.type) {
      case 'function':
        return async () => {
          const start = Date.now()
          try {
            const value = await target.fn()
            return {
              value,
              responseMs: Date.now() - start,
              timestamp: Date.now(),
            }
          } catch (e) {
            return {
              value: undefined,
              responseMs: Date.now() - start,
              error: e instanceof Error ? e : new Error(String(e)),
              timestamp: Date.now(),
            }
          }
        }
      case 'http':
        return async () => {
          if (target.probe) {
            return target.probe()
          }
          throw new Error(`HTTP probe not implemented for ${target.url}: supply a probe function`)
        }
      case 'process':
        return async () => {
          if (target.probe) {
            return target.probe()
          }
          throw new Error(`Process probe not implemented for pid ${target.pid}: supply a probe function`)
        }
      case 'stream':
        return async () => {
          const start = Date.now()
          try {
            const value = await target.source.read()
            return {
              value,
              responseMs: Date.now() - start,
              timestamp: Date.now(),
            }
          } catch (e) {
            return {
              value: undefined,
              responseMs: Date.now() - start,
              error: e instanceof Error ? e : new Error(String(e)),
              timestamp: Date.now(),
            }
          }
        }
      case 'custom':
        return async () => {
          try {
            return await target.probe()
          } catch (e) {
            return {
              value: undefined,
              responseMs: 0,
              error: e instanceof Error ? e : new Error(String(e)),
              timestamp: Date.now(),
            }
          }
        }
    }
  }

  const rawProbe = buildProbeFn()

  // The circuit: until 29 Nov 2026 this was the level 2 circuit breaker around the probe, which
  // counts thrown errors only. The probes of a function, a stream or a custom target return their
  // errors instead of throwing them, so the circuit never opened for them; and nothing brought
  // the health back from dead.
  let _cbOpen = false
  let _cbReopenAt = 0
  let _cbTrying = false // the trial's probe is out: let through the open circuit and not landed yet
  let _timer: ReturnType<typeof setInterval> | null = null
  let _running = false

  function transitionHealth(event: string): void {
    const prev = healthMachine.state() as HealthState
    const result = healthMachine.send(event)
    if (isOk(result)) {
      const next = healthMachine.state() as HealthState
      if (prev !== next) {
        onStateChange?.(prev, next)
        emitterInst.emit('stateChange', { from: prev, to: next })
      }
    }
  }

  /**
   * Every rule on one reading, then the health: the rules proved in Lean (Level4.lean). A rule
   * alerts whenever its condition is met, unless it alerted less than `cooldownMs` ago; health is
   * critical while a critical rule is active, degraded while a warning rule is, and healthy after
   * `recoveryReadings` clean readings. Until 29 Nov 2026 a rule that recovered and came back alerted
   * inside its cooldown, the health moved only on an alert that was sent (a suppressed one, or a
   * critical rule passing with a warning still on, changed nothing), and a windowed rule stopped
   * being active on any reading without an anomaly, while its window still held enough.
   */
  function evaluateRules(reading: ProbeResult, t: number): void {
    const alerts: DetectionRule[] = []
    const recoveries: DetectionRule[] = []
    let unknown = false // a warning or critical rule could not be checked on this reading
    for (const rule of [..._rules]) {
      // A check that throws says nothing about the reading: its error is emitted and the rule stays
      // exactly as it was, active or not, with its streak, its window and its cooldown. (6 Dec 2026:
      // it counted as "no anomaly", so an active rule recovered and the health improved because the
      // check itself had broken.)
      let isAnomaly: boolean
      try {
        isAnomaly = Boolean(rule.check(reading))
      } catch (e) {
        unknown = unknown || rule.severity === 'critical' || rule.severity === 'warn'
        emitterInst.emit('error', e instanceof Error ? e : new Error(String(e)))
        continue
      }
      if (isAnomaly) emitterInst.emit('anomaly', { rule: rule.name, reading })
      const streak = isAnomaly ? (_consecutiveCounts.get(rule.name) ?? 0) + 1 : 0
      _consecutiveCounts.set(rule.name, streak)
      let triggered: boolean
      if (rule.window) {
        const win = _windowReadings.get(rule.name) ?? []
        win.push(isAnomaly)
        while (win.length > rule.window.size) win.shift()
        _windowReadings.set(rule.name, win)
        triggered = win.filter(Boolean).length >= rule.window.threshold
      } else if (rule.consecutive !== undefined && rule.consecutive > 1) {
        triggered = isAnomaly && streak >= rule.consecutive
      } else {
        triggered = isAnomaly
      }
      const wasActive = _activeAlerts.get(rule.name) ?? false
      _activeAlerts.set(rule.name, triggered)
      if (triggered) {
        const last = _lastAlertTime.get(rule.name)
        if (last === undefined || last + cooldownMs <= t) {
          _lastAlertTime.set(rule.name, t)
          alerts.push(rule)
        }
      } else if (wasActive) {
        recoveries.push(rule)
      }
    }

    const active = _rules.filter((r) => _activeAlerts.get(r.name) ?? false)
    const critical = active.some((r) => r.severity === 'critical')
    const warn = active.some((r) => r.severity === 'warn')
    // A reading on which a warning or critical rule could not be checked is not known to be clean:
    // it does not count towards the recovery, and does not undo the count either.
    _consecutiveClean = critical || warn ? 0 : _consecutiveClean + (unknown ? 0 : 1)
    if (critical) setHealth('critical')
    else if (warn) setHealth('degraded')
    else if (_consecutiveClean >= recoveryReadings) setHealth('healthy')

    const state = healthMachine.state() as HealthState
    for (const rule of alerts) {
      const alert: Alert = {
        rule: rule.name, severity: rule.severity, reading, history: [..._history], timestamp: t,
        process: processId, state, message: `Anomaly detected by rule "${rule.name}": severity=${rule.severity}`,
      }
      alertFn(alert)
      emitterInst.emit('alert', alert)
    }
    for (const rule of recoveries) {
      const recoveryAlert: Alert = {
        rule: rule.name, severity: rule.severity, reading, history: [..._history], timestamp: t,
        process: processId, state, message: `Recovery: rule "${rule.name}" is no longer anomalous`,
      }
      emitterInst.emit('recovery', recoveryAlert)
      onRecovery?.(recoveryAlert)
    }
  }

  function severityRank(s: Severity): number {
    switch (s) {
      case 'info': return 0
      case 'warn': return 1
      case 'critical': return 2
    }
  }

  async function probeOnce(): Promise<ProbeResult> {
    let timer: ReturnType<typeof setTimeout> | undefined
    try {
      const timeoutPromise = new Promise<never>((_, reject) => {
        timer = setTimeout(() => reject(new Error('Probe timeout')), Math.min(intervalMs * 2, MAX_TIMER_MS))
      })
      return await Promise.race([rawProbe(), timeoutPromise])
    } catch (e) {
      return { value: undefined, responseMs: 0, error: e instanceof Error ? e : new Error(String(e)), timestamp: clock() }
    } finally {
      clearTimeout(timer)
    }
  }

  function keep(reading: ProbeResult): void {
    _history.push(reading)
    if (_history.length > maxHistory) _history.shift()
    emitterInst.emit('probe', reading)
  }

  /**
   * One probe, by the rules of the circuit; the loop and check() both use it.
   *
   * On an open circuit the first check to come once the reset has passed is the trial, and there is
   * one: while its probe is out, every other check, from the loop or made by hand, probes nothing
   * and is told `circuit open`. (7 Dec 2026: any check that came while the trial was out probed
   * too, so a dead target got two probes and each outcome moved the circuit.) A result that lands
   * on an open circuit and is not the trial's (its probe was started before the circuit opened) is
   * kept in the history and changes nothing else. (It was handled as on a closed circuit: a failure
   * opened the circuit again and moved the wait, a clean reading made the health healthy with the
   * circuit still open.) Lean: bAsk, bLand, bd_no_second_trial, bd_late_result_changes_nothing.
   */
  async function performProbe(): Promise<ProbeResult> {
    const t = clock()
    let trial = false
    if (_cbOpen) {
      if (_cbTrying || t < _cbReopenAt) {
        return { value: undefined, responseMs: 0, error: new Error('circuit open'), timestamp: t }
      }
      _cbTrying = trial = true
    }
    let reading: ProbeResult
    try {
      reading = await probeOnce()
    } finally {
      if (trial) _cbTrying = false
    }
    keep(reading)
    if (_cbOpen) {
      if (!trial) return reading
      if (reading.error) {
        _cbReopenAt = t + cbResetMs
        return reading
      }
      _cbOpen = false
      _consecutiveProbeFailures = 0
      _consecutiveClean = 0
      setHealth('healthy')
      evaluateRules(reading, t)
      return reading
    }
    _consecutiveProbeFailures = reading.error ? _consecutiveProbeFailures + 1 : 0
    if (_consecutiveProbeFailures >= cbThreshold) {
      _cbOpen = true
      _cbReopenAt = t + cbResetMs
      emitterInst.emit('circuitOpen', undefined)
      setHealth('dead')
      return reading
    }
    evaluateRules(reading, t)
    return reading
  }

  return {
    start(): void {
      if (_running) return
      _running = true
      _timer = setInterval(() => {
        performProbe().catch(e => {
          emitterInst.emit('error', e instanceof Error ? e : new Error(String(e)))
        })
      }, Math.min(intervalMs, MAX_TIMER_MS))
    },

    stop(): void {
      if (_timer !== null) {
        clearInterval(_timer)
        _timer = null
      }
      _running = false
    },

    async check(): Promise<ProbeResult> {
      return performProbe()
    },

    state(): HealthState {
      return healthMachine.state() as HealthState
    },

    history(n?: number): ProbeResult[] {
      if (n === undefined) return [..._history]
      return _history.slice(-n)
    },

    addRule(rule: DetectionRule): void {
      _rules.push(rule)
    },

    removeRule(name: string): void {
      const idx = _rules.findIndex(r => r.name === name)
      if (idx !== -1) {
        _rules.splice(idx, 1)
        _consecutiveCounts.delete(name)
        _windowReadings.delete(name)
        _activeAlerts.delete(name)
        _lastAlertTime.delete(name)
      }
    },

    on<E extends BugDetectorEvent>(event: E, fn: (payload: BugDetectorEventMap[E]) => void): Unsubscribe {
      return emitterInst.on(event as string & E, fn as (data: BugDetectorEventMap[typeof event]) => void)
    },
  }
}

export default { bugDetector }
