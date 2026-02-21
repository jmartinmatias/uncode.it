# SPEC: bug-detector

## Purpose
Observe a running process in real-time, detect anomalous behavior (bugs, crashes, degradation), and immediately flash an alert. The "immune system" of a software organism — it doesn't fix the bug, it detects it and screams.

## Composed From

### Level 3 (Cells)
- `monitor` — continuous observation loop with threshold checking
- `pipeline` — chain multiple detection strategies in sequence
- `state-machine` — track process health states (healthy → degraded → critical → dead)

### Level 2 (Proteins)
- `result` — Ok(healthy) | Error(bug) — every check returns explicit success/failure
- `validator` — rule engine: define what "correct behavior" looks like
- `matcher` — pattern match on error signatures, stack traces, output shapes
- `stream` — continuous observation feed
- `emitter` — event bus for alerts, recoveries, state changes
- `circuit-breaker` — stop probing a confirmed-dead process

### Level 1 (Molecules)
- `try-catch` — safely execute the probe without crashing the detector itself
- `tap` — observe process output without modifying it
- `map` — transform raw output into health signals
- `filter` — pass through only anomalous signals
- `debounce` — suppress alert storms on flapping processes
- `fallback` — default to "unknown" if probe itself fails
- `reduce` — accumulate error rates over sliding window
- `merge` — combine results from multiple detection strategies

### Level 0 (Axioms)
- `compose` — chain: probe → validate → classify → alert
- `apply` — execute probe function against target process
- `not` — invert health predicates (healthy → detect unhealthy)
- `identity` — passthrough for healthy readings (no transformation)
- `if-then` — branch on health status

## Interface (pseudocode)
```
bugDetector(target, rules, alertFn, options?) → BugDetector

Where:
  target: ProcessTarget
    | { type: 'function', fn: () → any }           // probe a function
    | { type: 'http', url: string }                  // probe an endpoint
    | { type: 'process', pid: number }               // probe a system process
    | { type: 'stream', source: Stream }             // observe a data stream
    | { type: 'custom', probe: () → ProbeResult }    // custom probe

  rules: DetectionRule[]
    DetectionRule = {
      name: string,
      check: (reading: ProbeResult) → boolean,   // true = anomaly detected
      severity: 'info' | 'warn' | 'critical',
      consecutive?: number,                        // require N consecutive failures (default 1)
      window?: { size: number, threshold: number } // e.g., 3 out of 5 readings fail
    }

  alertFn: (alert: Alert) → void    // the "flash" — what to do when bug is found
    Alert = {
      rule: string,                  // which rule triggered
      severity: 'info' | 'warn' | 'critical',
      reading: ProbeResult,          // the reading that triggered it
      history: ProbeResult[],        // recent readings for context
      timestamp: number,
      process: string,               // target identifier
      state: HealthState,            // current state machine position
      message: string                // human-readable description
    }

  options?: {
    intervalMs?: number,             // probe frequency (default 5000)
    cooldownMs?: number,             // suppress duplicate alerts (default 60000)
    maxHistory?: number,             // readings to keep (default 100)
    circuitBreaker?: {
      threshold: number,             // consecutive failures before stopping (default 10)
      resetMs: number                // try again after this long (default 300000)
    },
    onStateChange?: (from, to) → void,
    onRecovery?: (alert: Alert) → void
  }

bugDetector.start()        → void
bugDetector.stop()         → void
bugDetector.check()        → Promise<ProbeResult>   // manual one-shot
bugDetector.state()        → HealthState             // 'healthy' | 'degraded' | 'critical' | 'dead'
bugDetector.history(n?)    → ProbeResult[]
bugDetector.addRule(rule)  → void                    // hot-add detection rules
bugDetector.removeRule(name) → void
bugDetector.on(event, fn)  → unsubscribe

Events: 'probe', 'anomaly', 'alert', 'recovery', 'stateChange', 'circuitOpen', 'error'

ProbeResult = {
  value: any,              // raw output from probe
  responseMs: number,      // how long the probe took
  error?: Error,           // if probe threw
  timestamp: number,
  metadata?: Record<string, any>
}

HealthState = 'healthy' | 'degraded' | 'critical' | 'dead'
```

## Behavior

### Observation Loop
- Probes the target at `intervalMs` intervals
- Each probe is wrapped in `try-catch` — detector never crashes from a bad probe
- Probe timeout: if probe takes longer than `intervalMs * 2`, force-timeout and record as error
- Each probe result is stored in rolling history

### Detection Pipeline
- Every `ProbeResult` flows through ALL rules in sequence (pipeline)
- Rules are evaluated independently — multiple rules can fire on the same reading
- `consecutive` mode: rule only fires after N consecutive anomalies (reduces false positives)
- `window` mode: rule fires when threshold-of-N readings in window are anomalous (e.g., 3/5)
- Default mode (no consecutive, no window): fires on every anomalous reading

### State Machine
```
healthy → degraded    (first 'warn' alert)
healthy → critical    (first 'critical' alert)
degraded → critical   (any 'critical' alert while degraded)
degraded → healthy    (all rules pass for N consecutive readings)
critical → degraded   (critical rule recovers, warn rules still active)
critical → healthy    (all rules pass for N consecutive readings)
any → dead            (circuit breaker opens — too many consecutive failures)
dead → healthy        (circuit breaker half-open test succeeds)
```

### Alert Lifecycle
1. Rule check returns `true` (anomaly detected)
2. Check consecutive/window constraints
3. If constraints met → create `Alert` object
4. Check cooldown — if same rule fired within `cooldownMs`, suppress
5. If not suppressed → call `alertFn(alert)` (THE FLASH)
6. Emit 'alert' event
7. Update state machine

### Recovery
- When a previously-triggered rule starts passing again:
  - Emit 'recovery' event with the original alert context
  - Call `onRecovery` if provided
  - Update state machine (may transition back to healthy)

### Circuit Breaker
- If probe fails `threshold` times consecutively → state becomes 'dead'
- Emit 'circuitOpen' — stop probing
- After `resetMs` → try one probe (half-open)
- If succeeds → resume normal operation
- If fails → back to dead, restart timer

## Composition Trace (Proof of Ancestry)

Every behavior traces to Level 0:

| Behavior | Composed From | Traces To (Level 0) |
|----------|--------------|---------------------|
| Probe execution | `try-catch` → `apply` | `apply(probe, target)` |
| Output observation | `tap` | `compose(probe, tap(log))` |
| Health classification | `validator` → `if-then` | `if-then(rule.check, alert, identity)` |
| Error capture | `result` → `try-catch` | `apply(tryCatch(probe, handler), target)` |
| Pattern matching | `matcher` → `if-then` | nested `if-then` chains |
| Alert suppression | `debounce` → `memo` | `compose(debounce, alertFn)` |
| State tracking | `state-machine` → `reduce` | `reduce(transitions, state, events)` |
| Multi-strategy | `pipeline` → `compose` | `compose(rule1, compose(rule2, rule3))` |
| Failure isolation | `circuit-breaker` → `guard` | `if-then(isOpen, reject, apply(probe))` |

## Why It Matters
- First "real tool" composed entirely from uncode.it primitives
- Proves the composition model works from axioms to production software
- The `alertFn` is pluggable — Telegram, email, LED, webhook, sound, anything
- Detection rules are data, not code — can be hot-loaded, stored, shared
- The entire detector is itself a composable function — you can `monitor` a `bugDetector`
