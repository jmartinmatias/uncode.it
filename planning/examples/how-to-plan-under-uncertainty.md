# How to Plan Under Uncertainty

> Solved with `pipe(assumption, scenario, option, hedge, trigger, checkpoint, adapt)`

A product team must commit to a 6-month roadmap when the market direction is genuinely unclear — two plausible futures exist, and betting entirely on one could be catastrophic.

---

## Step 1: assumption — Enumerate what must be true for each path to make sense

Every roadmap is built on assumptions about the world. The failure mode is not having assumptions — it is having them implicitly. Surface every assumption behind the proposed roadmap before any work is committed.

```
assumption(
  enumerate: all_beliefs_embedded_in_current_plan,
  classify: [load_bearing, directional, background],
  rate: [confidence, time_to_falsify, consequence_if_wrong]
)
→ 11 assumptions: 3 load-bearing, 5 directional, 3 background
→ load-bearing: ["Enterprise segment adopts first", "Competitor X ships in Q3", "Pricing model scales with seats"]
```

---

## Step 2: scenario — Build full futures, not just optimistic ones

A scenario is not a risk. It is a complete, internally consistent description of a possible future state. Build at least two: one where your core assumptions hold, one where the most load-bearing assumption fails.

```
scenario([
  {
    name: "Enterprise-first",
    world: "B2B demand dominates; enterprise customers pay for compliance features",
    critical_assumption: "Enterprise segment adopts first",
    roadmap_implication: "Build SSO, audit logs, admin controls in H1"
  },
  {
    name: "PLG-first",
    world: "Bottom-up adoption drives growth; SMB users spread the product virally",
    critical_assumption: "Enterprise segment adopts first — FAILS",
    roadmap_implication: "Build onboarding, sharing, free tier in H1"
  }
])
```

---

## Step 3: option — Identify work that is valuable in multiple scenarios

An option is an investment that preserves future choice. Before committing to scenario-specific work, find the subset of the roadmap that delivers value regardless of which future arrives. Prioritize options over bets.

```
option(
  evaluate: all_roadmap_items,
  filter: "valuable in scenario_A AND scenario_B",
  output: option_set
)
→ option_set: [core data model, API foundation, auth system, analytics instrumentation]
→ scenario-specific: [SSO (Enterprise-first only), free tier (PLG-first only)]
```

---

## Step 4: hedge — Make small bets on both scenarios, not a full bet on one

A hedge is a deliberate partial investment in a scenario you are not primarily pursuing. It costs something now to preserve the ability to pivot if the other scenario materializes. Size the hedge proportionally to your uncertainty.

```
hedge(
  primary_scenario: "Enterprise-first" (confidence: 0.6),
  hedge_scenario: "PLG-first" (confidence: 0.4),
  allocation: [
    Q1_Q2: 80% enterprise features, 20% PLG-compatible foundations,
    Q3: reassess based on trigger signals
  ],
  cost: 20% velocity reduction vs pure-bet strategy,
  value: avoids 100% rewrite if primary assumption fails
)
```

---

## Step 5: trigger — Define the signals that will change the plan

A trigger is a pre-committed decision rule: "If X happens, we shift to scenario B." Without triggers, scenario plans collapse into paralysis or are ignored entirely. Define them before the signals arrive.

```
trigger([
  {
    signal: "Enterprise pipeline conversion < 15% by month 2",
    decision: activate_PLG_pivot,
    owner: CEO + product_lead,
    review_at: checkpoint_month_2
  },
  {
    signal: "5 enterprise deals closed before month 3",
    decision: double_down_on_enterprise,
    owner: product_lead,
    review_at: checkpoint_month_3
  }
])
→ trigger_log with signal, decision, owner, and checkpoint bound to each
```

---

## Step 6: checkpoint — Create deliberate moments to re-evaluate

Checkpoints are not status updates. They are structured decision points where you evaluate: did the triggers fire? Did assumptions hold? Does the current scenario still represent the best-available picture of reality?

```
checkpoint(
  schedule: [month_2, month_3, month_5],
  evaluate: [trigger_signals, assumption_status, new_market_evidence],
  decision: [continue_current_scenario | activate_trigger | blend_scenarios],
  artifact: updated_assumption_log + scenario_confidence_update
)
```

---

## Step 7: adapt — Treat plan revision as the expected outcome, not the failure

When a trigger fires or a checkpoint reveals violated assumptions, revision is the correct response. A plan that could not be revised in the face of new evidence was not a plan — it was a script.

```
adapt(
  trigger: checkpoint_month_2.result = "Enterprise pipeline at 8% — trigger fires",
  action: shift_allocation(PLG_features → 60%, enterprise_features → 40%),
  preserve: option_set — these ship regardless,
  update: scenario_confidence(PLG-first: 0.65, Enterprise-first: 0.35),
  communicate: stakeholders_within_48_hours
)
→ revised_roadmap with rationale preserved in assumption_log
```

---

Planning under uncertainty is not about choosing the right scenario — it is about designing a plan that remains partially valid across multiple futures while staying oriented toward the goal. The options are your foundation; the hedge is your insurance; and the triggers are what convert a scenario plan from a thought experiment into an actionable decision system.
