# How to Deploy an AI Agent Safely

> Solved with `pipe(guard, factory, council, registry, monitor, circuit-breaker, observer, result)`

You have an AI agent ready to deploy into production. The agent will take autonomous actions. How do you deploy it so that failures are contained, quality is verified, and the system learns from what happens?

---

## Step 1: guard — Enforce pre-deployment requirements

Before the agent touches production, verify hard requirements:
- Does it have a defined scope (what it can and cannot do)?
- Has it passed a council evaluation at threshold ≥ 4.5/5.0?
- Is there a kill switch (a way to stop it)?
- Is its action space reversible or are irreversible actions explicitly bounded?

```
guard([
  has_defined_scope,
  council_score_above_threshold,
  kill_switch_exists,
  irreversible_actions_bounded
])
→ passes: proceed to deployment
→ fails: Err("deployment blocked — pre-deployment requirements not met")
```

---

## Step 2: factory — Lock the agent specification

Before deploying, the agent's behavioral specification must be locked. The factory process ensures it has been built to spec, evaluated, and approved.

```
factory(
  spec: agent_behavioral_spec,
  threshold: 4.5,
  max_attempts: 5
)
→ Ok(locked_agent) — spec verified, implementation locked
→ Err("spec unachievable") — raise threshold or revise spec
```

A deployed agent that was never locked is a liability. The factory is the quality gate.

---

## Step 3: council — Evaluate before every promotion

Each time the agent is promoted (dev → staging → production), run a full council evaluation:

```
council(
  artifact: agent_implementation,
  criteria: [correctness, performance, security, elegance, composability]
)
→ scores: {correctness: 4.8, performance: 4.2, security: 4.9, elegance: 4.1, composability: 4.6}
→ overall: 4.52 — PASS
```

Security dimension is non-negotiable: a score below 4.0 on security blocks promotion regardless of other scores.

---

## Step 4: registry — Publish the agent's capabilities

Register the deployed agent with its declared capabilities, scope, and version. This enables the federation to route to it correctly and the discoverer to detect when a newer capability supersedes it.

```
registry.publish({
  name: "document-review-agent",
  version: "1.2.0",
  capabilities: ["document-analysis", "compliance-check", "risk-scoring"],
  scope: { max_document_size: "10MB", output_only: true },
  council_score: 4.52
})
```

---

## Step 5: monitor — Observe every action in production

Attach a monitor to the deployed agent. Every action, decision, and outcome is recorded.

```
monitor(
  agent: deployed_agent,
  metrics: [action_count, error_rate, latency_p99, scope_violations],
  alert_thresholds: { error_rate: 0.05, scope_violations: 0 }
)
```

Scope violations (agent acting outside its declared scope) trigger immediate alerts — not just logging.

---

## Step 6: circuit-breaker — Contain failure automatically

Wrap the agent in a circuit breaker. If error rate exceeds threshold, the circuit opens and the agent stops taking actions.

```
circuit-breaker(
  agent: monitored_agent,
  failure_threshold: 5,         // open after 5 consecutive failures
  reset_timeout: 300_seconds,   // half-open after 5 minutes
  on_open: notify_oncall        // alert team when circuit opens
)
```

The circuit breaker is the automatic kill switch. It fires before a human has to intervene.

---

## Step 7: observer — Learn from production behavior

After sufficient operation time, attach an observer to analyze what the agent actually does vs what it was designed to do.

```
observer(
  ecosystems: [production_agent_logs],
  window: "30 days",
  min_sample: 100 actions
)
→ insights:
  - "document-analysis composed with risk-scoring in 94% of cases — merge candidate"
  - "compliance-check used only 3 times in 30 days — deprecation candidate"
  - "new pattern emerging: agent combining risk-scoring + notification-system — not in spec"
```

The observer reveals what the agent actually became in production, which often differs from the design.

---

## Step 8: result — Explicit deployment status

The deployment is either healthy or it isn't. Carry the status explicitly.

```
result(deployment_health_check)
→ Ok({
    status: "healthy",
    uptime: "30 days",
    error_rate: 0.012,
    circuit_state: "closed",
    council_last_reviewed: "2026-03-01"
  })
→ Err({
    status: "degraded",
    reason: "error_rate 0.08 exceeds threshold 0.05",
    circuit_state: "open",
    action_required: "investigate root cause before reopening"
  })
```

---

## Key Insight

The factory and council are often treated as pre-deployment bureaucracy. This recipe shows they are structural: a deployed agent that was never factory-locked has no quality guarantee, and an agent that was never council-evaluated has no security audit. The deployment is only as trustworthy as the process that built it.
