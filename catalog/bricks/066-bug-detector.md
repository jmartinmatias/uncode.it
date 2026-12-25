# 066 · bug-detector

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

Observe a running process in real-time, detect anomalous behavior (bugs, crashes, degradation), and immediately flash an alert. The "immune system" of a software organism: it doesn't fix the bug, it detects it and screams.

## Interface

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

  alertFn: (alert: Alert) → void    // the "flash": what to do when bug is found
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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [monitor](057-monitor.md) (level 3), [state-machine](061-state-machine.md) (level 3).

## Used by

No other brick imports it.

## Rules proved

19 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `bd_alert_needs_the_rule`: An alert goes only from a rule whose condition is met: a plain rule on an anomaly, a consecutive one on `n` anomalies in a row, a windowed one on `thr` anomalies in its window.
- `bd_cooldown_holds`: No alert inside the cooldown: a rule alerts only when it never did, or `cooldown` has passed since its last alert; and an alert sets its last time.
- `bd_last_moves_only_on_alert`: Only an alert moves the last alert time.
- `bd_recovery_after_active`: A recovery comes only from a rule that was active and no longer triggers.
- `bd_health_follows_rules`: Health follows the active rules: critical while a critical rule is active, degraded while only warning rules are, and never healthy while either is.
- `bd_open_circuit_waits`: While the circuit is open and the reset has not passed, nothing is probed and nothing changes.
- `bd_failures_open_the_circuit`: `threshold` failed probes in a row open the circuit: the health is dead, no alert goes, and the next probe waits for the reset.
- `bd_failed_retry_stays_dead`: A dead detector stays dead until a probe succeeds: a failed probe after the reset keeps the circuit open and only moves the next try.
- `bd_dead_only_by_the_circuit`: Only the circuit makes the detector dead: a probe with the circuit closed that does not open it leaves a detector that was not dead not dead.
- `bd_trial_needs_the_reset`: A check let through on an open circuit is the trial: the reset has passed and no trial was out.
- `bd_no_second_trial`: While the trial is out no other check probes, at whatever time it asks and whoever makes it, and asking changes nothing: one trial, not two.
- `bd_no_second_trial_however_many`: The same for any number of checks that ask while the trial is out.
- `bd_trial_decides`: The trial decides, and then it is over: a failure keeps the circuit open and the next try waits for the reset again; a reading closes the circuit.
- `bd_late_result_changes_nothing`: A result that lands on an open circuit and is not the trial's changes nothing: its probe was started before the circuit opened, and the circuit is decided by the trial alone.
- `bd_trial_only_while_open`: A trial is out only while the circuit is open: asking and landing keep it so.
- `bd_dropped_trial_frees_the_next`: A trial that ended with no result does not hold the circuit: the next check after the reset is the trial.
- `bd_whole_check_leaves_no_trial`: A check with nothing in between never leaves a trial out.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/bug-detector` |
| Python | `implementations/python/level-4/bug-detector` |
| Go | `implementations/go/level-4/bug-detector` |
| Rust | `implementations/rust/level-4/src/bug_detector.rs` |
| lunna | `implementations/lunna/level-4/bug_detector.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/bug-detector` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/bug_detector_diff.py`, 800 cases.

## Faults found

16 rows in `BUGS.md`: 9 failed the spec as it stood, 6 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 297 to 307, 525 to 526, 668 to 669, 715.

## Limits and open points

- Still open: Bug-detector, seen and left: results of overlapping checks on a closed circuit are applied in the order they land with the time they were asked, so a rule's last-alert time can go backwards (model and code agree).

## Spec

`specs/level-4/bug-detector/SPEC.md`, `specs/level-4/bug-detector/SCENARIOS.md`
