# SPEC: bug-detector

## Purpose
Observe a running process in real-time, detect anomalous behavior (bugs, crashes, degradation), and immediately flash an alert. The "immune system" of a software organism: it doesn't fix the bug, it detects it and screams.

## Composed From

### Level 3 (Cells)
- `monitor`: continuous observation loop with threshold checking
- `pipeline`: chain multiple detection strategies in sequence
- `state-machine`: track process health states (healthy → degraded → critical → dead)

### Level 2 (Proteins)
- `result`: Ok(healthy) | Error(bug): every check returns explicit success/failure
- `validator`: rule engine: define what "correct behavior" looks like
- `matcher`: pattern match on error signatures, stack traces, output shapes
- `stream`: continuous observation feed
- `emitter`: event bus for alerts, recoveries, state changes
- `circuit-breaker`: stop probing a confirmed-dead process

### Level 1 (Molecules)
- `try-catch`: safely execute the probe without crashing the detector itself
- `tap`: observe process output without modifying it
- `map`: transform raw output into health signals
- `filter`: pass through only anomalous signals
- `debounce`: suppress alert storms on flapping processes
- `fallback`: default to "unknown" if probe itself fails
- `reduce`: accumulate error rates over sliding window
- `merge`: combine results from multiple detection strategies

### Level 0 (Axioms)
- `compose`: chain: probe → validate → classify → alert
- `apply`: execute probe function against target process
- `not`: invert health predicates (healthy → detect unhealthy)
- `identity`: passthrough for healthy readings (no transformation)
- `if-then`: branch on health status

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

## Behavior

### Observation Loop
- Probes the target at `intervalMs` intervals
- Each probe is wrapped in `try-catch`: detector never crashes from a bad probe
- Probe timeout: if probe takes longer than `intervalMs * 2`, force-timeout and record as error
- Each probe result is stored in rolling history

### Detection Pipeline
- Every `ProbeResult` flows through ALL rules in sequence (pipeline)
- Rules are evaluated independently: multiple rules can fire on the same reading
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
any → dead            (circuit breaker opens: too many consecutive failures)
dead → healthy        (circuit breaker half-open test succeeds)
```

### Alert Lifecycle
1. Rule check returns `true` (anomaly detected)
2. Check consecutive/window constraints
3. If constraints met → create `Alert` object
4. Check cooldown: if same rule fired within `cooldownMs`, suppress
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
- Emit 'circuitOpen': stop probing
- After `resetMs` → try one probe (half-open)
- If succeeds → resume normal operation
- If fails → back to dead, restart timer
- That one probe is the trial, and there is one: a check that comes while the circuit is open,
  from the loop or made by hand, probes nothing unless it is the trial (see "One trial, whoever
  asks" below)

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
- The `alertFn` is pluggable: Telegram, email, LED, webhook, sound, anything
- Detection rules are data, not code: can be hot-loaded, stored, shared
- The entire detector is itself a composable function: you can `monitor` a `bugDetector`

## Rules proved (29 Nov 2026)
Proved in Lean (`bd_*` in `proofs/lean/Uncode/Level4.lean`) on a model: a reading is a failed
probe, or the anomaly each rule sees; a rule is plain, consecutive (`n` in a row) or windowed
(`thr` of the last `size`). A rule whose condition is met alerts, unless it alerted less than
`cooldownMs` ago; one that stops meeting it recovers. Health is critical while a critical rule is
active, else degraded while a warning rule is, else healthy after `recoveryReadings` clean
readings in a row (default 1); info rules alert but do not change it. `threshold` failed probes in
a row open the circuit: the detector is dead, nothing is probed until `resetMs` has passed, and
then one probe decides. Timeouts, history, messages and the kinds of target are outside the model.
The code is tested against these rules.
- **An alert goes only from a rule whose condition is met.**
- **No alert inside the cooldown,** and an alert sets the rule's time; nothing else moves it.
- **A recovery comes only from a rule that was active.**
- **Health follows the active rules:** critical while a critical rule is active, degraded while only warning rules are, never healthy while either is.
- **The circuit opens after `threshold` failed probes in a row:** dead, no alert, the next try after the reset.
- **While the circuit is open and the reset has not passed, nothing is probed and nothing changes;** a failed retry stays dead, and only the circuit makes the detector dead.

Choices made where the spec was silent or the three languages differed (29 Nov 2026): the
cooldown holds across recoveries; a check that fails to run sees no anomaly; a manual `check`
follows the same rules as the loop (kept on 7 Dec 2026, and made true for checks that overlap);
a windowed rule takes precedence over `consecutive`.

Changed 6 Dec 2026:
- **A check that fails to run changes nothing for its rule, and its error is emitted** (`error`
  event). The rule stays as it was, active or not, with its streak, its window and its cooldown: no
  alert and no recovery from it; the rules after it are still checked. A reading on which a warning
  or critical rule could not be checked is not known to be clean, so it neither counts towards
  `recoveryReadings` nor sets the count back. (The choice of 29 Nov was "sees no anomaly", so when
  the check of an active rule began to throw, the rule recovered and the health improved because
  the check itself had broken, and nothing was said.)
- **`recoveryReadings` is 3 by default in all three languages.** On 30 Nov it had been set to 1
  everywhere (TypeScript had 3, fixed); "all rules pass for N consecutive readings" above is the
  rule, and one clean reading after a breach is not yet a recovery. Pass 1 to get the old default.
- **Left open on 6 Dec and decided on 7 Dec 2026 (next section): a manual `check` while the
  circuit is open.** Making it the half-open trial at any time (probe once; a success revives, a
  failure restarts the wait) was tried on 6 Dec 2026 and taken out again: 210 of 800 cases of
  `scripts/bug_detector_diff.py` disagreed with the Lean definition, which says nothing is probed
  while the circuit is open.

### One trial, whoever asks (7 Dec 2026)
The promise of the circuit is that a dead target is left alone for `resetMs` and then gets exactly
one probe, whose outcome closes the circuit or opens it again. A check is two moments: it asks to
probe, and later the result of its probe lands; the loop's tick and a `check` made by hand can
overlap. The rule, the same for both:

- **Before the reset has passed, a check probes nothing** and says so (`circuit open`,
  `ErrCircuitOpen`). This holds for a manual check too, as chosen on 29 Nov.
- **The first check to ask once the reset has passed is the trial. It counts as the one trial
  whether the loop made it or a person did.**
- **While the trial's probe is out, every other check is refused** in the same way, at whatever
  time it asks. It does not probe, it is not kept in the history, and it changes nothing.
- **The trial decides.** A failure keeps the detector dead and the wait starts again, counted from
  the time the trial asked. A reading closes the circuit and goes through the rules.
- **A result that lands on an open circuit and is not the trial's changes nothing.** Its probe was
  started while the circuit was closed and another probe opened the circuit meanwhile. The reading
  is given back to its caller and kept in the history; no count, no rule, no health and no wait
  moves.
- **A trial that ends with no result (in Python, a check that is cancelled) does not hold the
  circuit:** the next check after the reset is the trial.

Why a manual check is refused before the reset and is not an early trial: the trace above reads
"Failure isolation: `if-then(isOpen, reject, apply(probe))`", so an open circuit rejects; the
detector cannot tell an operator from a program that calls `check` in a loop, and if every such
call probed, the wait would mean nothing for any caller that polls; and `resetMs` is the setting
for how soon a dead target may be tried again, so an operator who wants to know sooner sets it
lower. What an operator's check must not do is add a second probe beside the loop's trial, and it
no longer does.

What was wrong (class A, all three languages; found on 7 Dec 2026 by reading `check` beside the
sentence "After `resetMs` → try one probe"): the circuit was looked at before the probe and not
again, so every check that asked while the trial's probe was out probed too. With the loop running
and one manual check, a dead target got two probes; in Go every check made in that moment probed. Each
outcome then moved the circuit: one failed and restarted the wait, another succeeded and revived.
And a result landing after the circuit had opened was handled as on a closed circuit: a failure
opened the circuit a second time (a second `circuitOpen` event) and moved the wait; a reading made
the health `healthy` with the circuit still open in TypeScript and Go, and in Python raised
`KeyError` out of `check` when a warning or critical rule was met. The Lean definition had one
step for a whole check, so it could not say any of this; it now has `bAsk`, `bLand` and `bDrop`,
and `bStep` is a check with nothing in between.

Proved in Lean on the model (`proofs/lean/Uncode/Level4.lean`):
- `bd_trial_needs_the_reset`: a check let through on an open circuit asked after the reset, with no trial out, and is now the trial.
- `bd_no_second_trial`, `bd_no_second_trial_however_many`: while the trial is out, any check at any time is refused and changes nothing, however many ask.
- `bd_trial_decides`: after the trial lands no trial is out; a failure leaves the circuit open with the wait moved, a reading closes it.
- `bd_late_result_changes_nothing`: a result that is not the trial's leaves an open circuit exactly as it was.
- `bd_trial_only_while_open`: a trial is out only while the circuit is open.
- `bd_dropped_trial_frees_the_next`: after a trial with no result, the next check after the reset is the trial.
- `bd_whole_check_leaves_no_trial`: a check with nothing in between never leaves a trial out.
- `bd_eval_keeps_the_circuit` (a step for the others): the rules do not touch the circuit.

`bd_failed_retry_stays_dead` now says "when no trial is out". Checks that overlap on a closed
circuit all count, each as its result lands; the model says so and the code is tested for it.
Outside the model: which of two checks that ask at the same instant becomes the trial (Go decides
under its lock).

### Checks that overlap, against the definition (7 Dec 2026)
`scripts/bug_detector_diff.py` now gives a third of its cases checks that overlap: a check whose
probe stays out, and later the landing of one of the probes that are out, in any order, with half
of the probes failing. Python, TypeScript and Go are driven with a probe that waits for the
script; the models in Rust and lunna are asked through `ask` and `land`. In the test suite: 800
cases (2975 alerts), 234 with overlap, 99 checks refused because the trial was out and 64 results
landed late on an open circuit; all five agree with the definition.
Ten planted faults were caught, nine of them on 300 cases: in Python a second check let through while
the trial is out (15 disagreed), a late result taken as the trial's (9), a failed trial waiting one
millisecond longer (2); in TypeScript the first (15) and a late result handled as on a closed circuit
(9); in Go the first (15) and a failed trial never let go (17); in the Rust model the first (15); in
the lunna model a late result taken as the trial's (12). The tenth was in the Lean definition (a
failed trial that stays out): the theorems no longer build.

### The code against the definition itself (29 Nov 2026)
`scripts/bug_detector_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/BugDetectorDiff.lean`), beside the bug detector in Python, TypeScript and Go, on
one clock, through manual checks: one to four rules of every severity and mode, up to twenty
probes, a quarter of them failing, random cooldowns, thresholds, resets and clean readings. On
every probe, which rules alerted, which recovered and the health must agree, and whether anything
was probed at all. In the test suite: 800 cases (4031 alerts), all three agree. The old code could
not be run this way (no clock); its faults were shown by tests that fail on it. Eleven planted
faults were caught on 300 cases: in Python the cooldown ignored (137 disagreed), an alert only when
a rule turns on, which is what the old code did (145), consecutive one short (128), the window
threshold strict (80), info counted as warn (103), no wait for the reset (91), the clean readings
ignored (90); in TypeScript no wait for the reset (88) and warning before critical (41); in Go the
circuit one failure late (108) and a window of one reading (76).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python: a lasting anomaly alerted once and never again.**
- **TypeScript and Go: a rule that recovered and came back alerted inside its cooldown.**
- **TypeScript: the circuit never opened for a function, stream or custom target, and nothing revived a dead detector.**
- **Go: a dead detector probed on every tick.**
- **TypeScript: the health moved only on a sent alert; critical never went to degraded; a windowed rule recovered while its window still held.**
- **Go: a rule check that panicked took the detector down.**
- **Python: an info rule degraded the health; a manual check ignored the circuit (also Go).**
- **All three: no clock and no setting for the clean readings; Python: no `on_state_change` and `on_recovery`.**
