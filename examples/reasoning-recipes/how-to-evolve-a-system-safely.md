# How to Evolve a System Without Breaking It

> Solved with `pipe(observer, discoverer, evolver, governor, registry, federation, result)`

Your reasoning system has been running for a year. It works, but it was designed for problems you had then, not problems you have now. How do you evolve it without breaking what's working?

---

## Step 1: observer — Understand what the system actually does

Before changing anything, observe. Run the observer for a full cycle to understand the current state.

```
observer(
  ecosystems: [reasoning_system_production],
  window: "90 days",
  min_sample: 50 uses_per_capability
)
→ insights:
  - "retry + timeout composed in 91% of cases — strong merge candidate"
  - "PEST-analysis used 1 time in 90 days — deprecation candidate"
  - "scenario-planning + pre-mortem appearing together with increasing frequency"
  - "guard appears in 78% of all pipelines — high-centrality primitive"
```

The observer tells you what the system is, not what it was designed to be. These may differ significantly after a year of real use.

---

## Step 2: discoverer — Find what's missing

With observation data in hand, run the discoverer to identify gaps — capabilities being improvised repeatedly that should be first-class.

```
discoverer(
  registry: current_capabilities,
  observations: observer_output,
  confidence_threshold: 0.75,
  max_proposals: 5
)
→ gap proposals:
  1. "bounded-retry" — retry+timeout composed in 91% of cases, confidence: 0.91
  2. "pre-post-mortem" — scenario-planning+pre-mortem, confidence: 0.84
  3. "stakeholder-map" — appears improvised in 3 independent ecosystems, confidence: 0.77
```

Don't act on all proposals at once. The discoverer gives you a prioritized backlog, not a mandate.

---

## Step 3: evolver — Test improvements before adopting them

For each proposed evolution, run a controlled experiment. Don't assume the proposed change is better — verify it.

```
evolver(
  control: current_retry_approach,
  variant: bounded_retry_proposal,
  measurement: council_evaluation,
  max_generations: 3
)
→ variant scores 4.7 vs control 4.2 — improvement confirmed
→ regression check: no capability degraded
→ verdict: adopt bounded-retry
```

The evolver prevents "this sounds better" from being treated as "this is better." Evidence first.

---

## Step 4: governor — Update the rules to reflect what you learned

The evolver changes capabilities. The governor changes the rules that govern how capabilities are evaluated and composed.

```
governor(
  federation: reasoning_federation,
  evidence: [evolver_results, observer_insights],
  proposed_changes: [
    { rule: "retry_weight", delta: +0.1 },      // retry proved more valuable
    { rule: "pest_weight", delta: -0.15 }        // PEST analysis rarely used
  ]
)
→ rule changes validated by council
→ "retry_weight" change applied (within ±0.2 bound)
→ "pest_weight" change applied
→ "PEST-analysis" scheduled for deprecation review (low usage + weight reduction)
```

The governor doesn't deprecate things directly — it adjusts the incentive structure so that low-value capabilities naturally fade from routing.

---

## Step 5: registry — Update the catalog

Publish new capabilities, update evolved ones, and schedule deprecations.

```
registry.publish(bounded_retry)         // new capability
registry.update(retry, version: "2.0")  // evolved capability
registry.deprecate(PEST_analysis, {
  successor: "competitive-landscape",   // replacement
  sunset_date: "2026-09-01"
})
```

The registry is the source of truth. A capability that exists but isn't registered doesn't officially exist.

---

## Step 6: federation — Validate routing still works

After evolving capabilities and updating rules, verify the federation routes correctly. Specifically: does the change in `retry_weight` cause any routing to shift in unexpected ways?

```
federation.validate(
  test_cases: [known_routing_scenarios],
  expected_routes: routing_snapshot_before_evolution
)
→ 47/50 routes unchanged ✅
→ 3 routes changed — review required:
  - "high-frequency-api-call" now routes to bounded-retry instead of retry
  - "critical-background-job" now routes to bounded-retry instead of retry
  - "user-facing-request" unchanged ✅
```

Review the 3 changed routes. If the change is intentional, accept. If not, roll back the weight change.

---

## Step 7: result — Explicit evolution outcome

```
result(system_evolution)
→ Ok({
    capabilities_added: ["bounded-retry", "pre-post-mortem"],
    capabilities_deprecated: ["PEST-analysis"],
    rules_updated: ["retry_weight: +0.1", "pest_weight: -0.15"],
    routing_changes_accepted: 3,
    regression_detected: false,
    next_observation_window: "2026-06-27"
  })
→ Err({
    reason: "regression detected in critical-background-job routing",
    rollback_applied: true,
    investigation_required: "bounded-retry performance under high concurrency"
  })
```

---

## Key Insight

The most important step is Step 1 — and it's the one most teams skip. You cannot safely evolve a system you don't observe. The observer tells you what the system became. The discoverer tells you what it needs. The evolver and governor change it. The registry and federation make the change real. Without observation first, evolution is guesswork.
