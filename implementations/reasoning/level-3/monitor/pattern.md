---
reviewed: 2026-03-27
---

# Monitor — Reasoning Pattern

## Pattern
Continuous observation with anomaly detection — watching for when things drift outside acceptable bounds and raising alerts.

## Structure
```
Given: A system, process, or situation that needs ongoing observation
Apply: Poll periodically, check against thresholds, track trends, and alert on anomalies
Yield: Early warning when something is going wrong, with trend data to support diagnosis
```

## When to Use
- When you need to detect problems before they become crises
- When gradual drift is dangerous but hard to notice without systematic tracking
- When different severity levels require different responses
- When you need historical data to distinguish signal from noise

## How It Works
1. Define what to observe (the probe) and how often (interval)
2. Define thresholds: what readings are info, warning, or critical?
3. Poll at the defined interval, record each reading
4. Compare each reading against thresholds — breach triggers an alert
5. Track recovery: when a breached threshold returns to normal, note it
6. Maintain a rolling window of readings for trend analysis
7. Apply cooldown: don't re-alert on the same issue within a window

## Example
You're a team lead monitoring your team's health over a quarter.

**Probe:** Weekly check-in survey (1-10 satisfaction, workload rating, blockers count)

**Thresholds:**
- **info:** satisfaction dips below 7 — note it, no action yet
- **warn:** satisfaction dips below 5 OR workload above 8 — schedule a 1:1
- **critical:** satisfaction below 3 OR more than 3 blockers for 2+ weeks — immediate intervention

**Rolling window (4 weeks):**
- Week 1: satisfaction 8, workload 6 — healthy
- Week 2: satisfaction 7, workload 7 — info: slight dip
- Week 3: satisfaction 5, workload 9 — warn: alert triggered, schedule 1:1
- Week 4: satisfaction 6, workload 7 — recovery event: workload improved after intervention

**Cooldown:** Don't re-alert on the same person's satisfaction within 2 weeks — give the intervention time to work.

**status():** "degraded" (one active warning). **history(4):** returns the last 4 readings for trend analysis.

## Failure Modes
- Alert fatigue: thresholds too sensitive, constant alerts that get ignored
- Blind spots: monitoring the wrong metrics while the real problem is unobserved
- False confidence: green dashboard, but the probe doesn't measure what actually matters
- Stale thresholds: thresholds set for conditions that no longer apply
- Alert storms: one underlying issue triggering cascading alerts across multiple monitors

## Composes With
- **Stream** — Readings form a stream that can be filtered, mapped, and analyzed
- **Validator** — Thresholds are validators applied to each reading
- **Emitter** — Alerts, recovery events, and readings are emitted to listeners
- **Circuit breaker** — If the probe itself keeps failing, circuit-break the monitor to prevent alert storms
- **Store** — Historical readings stored for trend analysis and reporting

## Antidote
Monitoring can create an illusion of control — watching metrics is not the same as understanding a system. If you're monitoring 50 dashboards but never talking to the people involved, you're measuring shadows. The most important signals often can't be quantified or polled. Combine monitoring with direct engagement — the best probe is sometimes a conversation, not a metric.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`monitor_*`) on a model; implementations are tested against them.
- **Raise the alarm when a line is newly crossed, not on every look;** say so again only after it was clear and the quiet period has passed.
- **A look that fails is itself bad news:** treat the state as critical until a good look comes back.
- **Keep the last few looks, failed ones too,** so whoever investigates sees what you saw.

