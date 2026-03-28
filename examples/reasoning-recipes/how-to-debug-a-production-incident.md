# How to Debug a Production Incident

> Solved with `pipe(timeout, split, map, race, try-catch, reduce, tap, result)`

A production system is down. Users are reporting errors. You have incomplete information and time pressure.

---

## Step 1: timeout — Set the investigation budget

Before touching anything, set a hard boundary: **30 minutes to find root cause; if not found, rollback**.

This is not a soft guideline — it's a contract. The timeout converts an open-ended crisis into a bounded investigation. After 30 minutes, the decision switches from "find root cause" to "restore service."

```
timeout(investigate, 30_minutes) → either root_cause or TIMEOUT_SIGNAL
```

---

## Step 2: split — Open parallel hypothesis tracks

Don't investigate sequentially. Split into parallel tracks simultaneously:

- **Track A**: Recent deployments — was anything deployed in the last 2 hours?
- **Track B**: Infrastructure — CPU, memory, disk, network anomalies?
- **Track C**: External dependencies — are third-party services degraded?
- **Track D**: Error patterns — what do the logs say? Is the error consistent or intermittent?

```
split(incident, [deployment_check, infra_check, dependency_check, log_analysis])
```

---

## Step 3: map — Apply the same diagnostic lens to each track

Each track produces raw signals. Map each one through the same evaluation: **"Is this a plausible root cause? Confidence: high/medium/low."**

```
map(score_hypothesis, [deployment_result, infra_result, dependency_result, log_result])
→ [(deployment: low), (infra: high — CPU spike at 14:32), (dependency: low), (logs: high — OOM errors)]
```

---

## Step 4: race — First high-confidence finding wins

You don't need certainty. Race the hypotheses: the first one to reach high confidence becomes your working theory. Don't wait for all tracks to complete.

```
race(hypotheses_by_confidence)
→ infra: CPU spike correlates with OOM errors at 14:32
```

---

## Step 5: try-catch — Attempt the fix; handle failure

Apply the fix based on your working theory. Wrap it in try-catch: if the fix fails or causes new errors, the handler restores the previous state.

```
try-catch(
  fn: apply_fix(increase_memory_limit),
  handler: (error) → rollback_to_last_stable + escalate(error)
)
```

---

## Step 6: tap — Log everything before it disappears

At every decision point, tap the pipeline to record: what you saw, what you decided, and why. Incidents are learning events — the audit trail is the product.

```
tap(log_incident_timeline)
```

---

## Step 7: reduce — Synthesize into an incident report

After resolution, reduce all findings into a single incident report: timeline, root cause, fix applied, impact scope, and follow-up actions.

```
reduce(
  [timeline, root_cause, fix_applied, impact, followups],
  synthesize_incident_report
)
→ Incident Report #4821
```

---

## Step 8: result — Carry success or failure explicitly

The incident either resolved or it didn't. Don't pretend success when the system is still degraded.

```
result(incident_resolution)
→ Ok("service restored at 14:58, root cause: memory limit too low, fix: +2GB")
→ or Err("root cause not found within timeout, rollback deployed, investigation continues")
```

---

## Key Insight

The timeout in Step 1 is what makes everything else possible. Without a time boundary, every step expands to fill available time. With the boundary, each step has urgency — and the final result is honest about whether you succeeded or ran out of time.
