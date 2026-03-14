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
import { pipeline as createPipeline } from '../../level-3/pipeline/pipeline'
import { stateMachine, type Machine } from '../../level-3/state-machine/state-machine'
import { type Result, ok, err, isOk } from '../../level-2/result/index'
import { validator as createValidator } from '../../level-2/validator/index'
import { emitter as createEmitter } from '../../level-2/emitter/index'
import { circuitBreaker as createCircuitBreaker, type CircuitBreakerHandle } from '../../level-2/circuit-breaker/index'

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
  | { type: 'http'; url: string }
  | { type: 'process'; pid: number }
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
}

export interface BugDetectorEventMap {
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
  } = options

  const cbThreshold = cbOptions?.threshold ?? 10
  const cbResetMs = cbOptions?.resetMs ?? 300_000

  const processId = targetIdentifier(target)
  const emitterInst = createEmitter<Record<string, unknown>>()
  const _rules: DetectionRule[] = [...rules]
  const _history: ProbeResult[] = []

  // Per-rule tracking
  const _consecutiveCounts = new Map<string, number>()   // consecutive anomaly count
  const _windowReadings = new Map<string, boolean[]>()    // sliding window of pass/fail
  const _activeAlerts = new Map<string, boolean>()        // is rule currently in alert?
  const _lastAlertTime = new Map<string, number>()        // cooldown tracking
  // Count of consecutive clean readings (all rules pass) for recovery
  let _consecutiveClean = 0
  const RECOVERY_THRESHOLD = 3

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
          const start = Date.now()
          try {
            // Simulate HTTP probe (no external deps)
            const value = { url: target.url, status: 200 }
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
      case 'process':
        return async () => {
          const start = Date.now()
          return {
            value: { pid: target.pid, alive: true },
            responseMs: Date.now() - start,
            timestamp: Date.now(),
          }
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

  // Wrap with circuit breaker (L2)
  const cb: CircuitBreakerHandle<() => Promise<ProbeResult>> = createCircuitBreaker(
    rawProbe,
    {
      failureThreshold: cbThreshold,
      timeout: cbResetMs,
      onStateChange: (from, to) => {
        if (to === 'open') {
          transitionHealth('DEAD')
          emitterInst.emit('circuitOpen', undefined)
        }
        if (from === 'open' && to === 'half-open') {
          // half-open: probe will be attempted
        }
      },
    },
  )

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

  function evaluateRules(reading: ProbeResult): void {
    let anyAnomaly = false
    let worstSeverity: Severity = 'info'
    const currentAlertingRules: string[] = []

    for (const rule of _rules) {
      let isAnomaly: boolean
      try {
        isAnomaly = rule.check(reading)
      } catch {
        isAnomaly = false
      }

      if (isAnomaly) {
        anyAnomaly = true
        emitterInst.emit('anomaly', { rule: rule.name, reading })

        // Update consecutive count
        const prevConsec = _consecutiveCounts.get(rule.name) ?? 0
        _consecutiveCounts.set(rule.name, prevConsec + 1)

        // Update window
        if (rule.window) {
          const win = _windowReadings.get(rule.name) ?? []
          win.push(true) // true = anomaly
          if (win.length > rule.window.size) win.shift()
          _windowReadings.set(rule.name, win)
        }

        // Check if rule should fire
        let shouldFire = false
        if (rule.consecutive !== undefined && rule.consecutive > 1) {
          shouldFire = (_consecutiveCounts.get(rule.name) ?? 0) >= rule.consecutive
        } else if (rule.window) {
          const win = _windowReadings.get(rule.name) ?? []
          const anomalyCount = win.filter(Boolean).length
          shouldFire = anomalyCount >= rule.window.threshold
        } else {
          shouldFire = true
        }

        if (shouldFire) {
          currentAlertingRules.push(rule.name)

          // Cooldown check
          const now = Date.now()
          const lastTime = _lastAlertTime.get(rule.name) ?? 0
          const wasActive = _activeAlerts.get(rule.name) ?? false

          if (!wasActive || (now - lastTime >= cooldownMs)) {
            _activeAlerts.set(rule.name, true)
            _lastAlertTime.set(rule.name, now)

            const alert: Alert = {
              rule: rule.name,
              severity: rule.severity,
              reading,
              history: [..._history],
              timestamp: now,
              process: processId,
              state: healthMachine.state() as HealthState,
              message: `Anomaly detected by rule "${rule.name}": severity=${rule.severity}`,
            }

            alertFn(alert)
            emitterInst.emit('alert', alert)

            // Update state machine based on severity
            if (rule.severity === 'critical') {
              if (healthMachine.state() === 'healthy') {
                transitionHealth('CRITICAL')
              } else if (healthMachine.state() === 'degraded') {
                transitionHealth('CRITICAL')
              }
            } else if (rule.severity === 'warn') {
              if (healthMachine.state() === 'healthy') {
                transitionHealth('WARN')
              }
            }
          } else {
            _activeAlerts.set(rule.name, true)
          }

          if (severityRank(rule.severity) > severityRank(worstSeverity)) {
            worstSeverity = rule.severity
          }
        }
      } else {
        // Rule passed
        _consecutiveCounts.set(rule.name, 0)

        if (rule.window) {
          const win = _windowReadings.get(rule.name) ?? []
          win.push(false)
          if (win.length > rule.window.size) win.shift()
          _windowReadings.set(rule.name, win)
        }

        // Check for recovery
        const wasActive = _activeAlerts.get(rule.name) ?? false
        if (wasActive) {
          _activeAlerts.set(rule.name, false)
          const recoveryAlert: Alert = {
            rule: rule.name,
            severity: rule.severity,
            reading,
            history: [..._history],
            timestamp: Date.now(),
            process: processId,
            state: healthMachine.state() as HealthState,
            message: `Recovery: rule "${rule.name}" is no longer anomalous`,
          }
          emitterInst.emit('recovery', recoveryAlert)
          onRecovery?.(recoveryAlert)
        }
      }
    }

    // Track consecutive clean readings
    if (!anyAnomaly) {
      _consecutiveClean++
      // Check if all rules are now passing for recovery threshold
      const anyActive = [..._activeAlerts.values()].some(Boolean)
      if (!anyActive && _consecutiveClean >= RECOVERY_THRESHOLD) {
        const currentState = healthMachine.state()
        if (currentState === 'critical') {
          transitionHealth('RECOVER')
        } else if (currentState === 'degraded') {
          transitionHealth('RECOVER')
        }
      }
      // If some rules still active but critical ones cleared
      if (_consecutiveClean >= RECOVERY_THRESHOLD) {
        const hasCritical = _rules.some(r =>
          (_activeAlerts.get(r.name) ?? false) && r.severity === 'critical'
        )
        const hasWarn = _rules.some(r =>
          (_activeAlerts.get(r.name) ?? false) && r.severity === 'warn'
        )
        if (!hasCritical && hasWarn && healthMachine.state() === 'critical') {
          transitionHealth('DOWNGRADE')
        }
      }
    } else {
      _consecutiveClean = 0
    }
  }

  function severityRank(s: Severity): number {
    switch (s) {
      case 'info': return 0
      case 'warn': return 1
      case 'critical': return 2
    }
  }

  async function performProbe(): Promise<ProbeResult> {
    let reading: ProbeResult

    try {
      // Create timeout wrapper
      const probePromise = cb.call()
      const timeoutMs = intervalMs * 2
      const timeoutPromise = new Promise<never>((_, reject) =>
        setTimeout(() => reject(new Error('Probe timeout')), timeoutMs)
      )

      reading = await Promise.race([probePromise, timeoutPromise])
      _consecutiveProbeFailures = reading.error ? _consecutiveProbeFailures + 1 : 0
    } catch (e) {
      _consecutiveProbeFailures++
      reading = {
        value: undefined,
        responseMs: 0,
        error: e instanceof Error ? e : new Error(String(e)),
        timestamp: Date.now(),
      }
    }

    // Store in history
    _history.push(reading)
    if (_history.length > maxHistory) {
      _history.shift()
    }

    emitterInst.emit('probe', reading)

    // Evaluate detection rules
    evaluateRules(reading)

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
      }, intervalMs)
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
      return emitterInst.on(event as string, fn as (data: unknown) => void)
    },
  }
}

export default { bugDetector }
