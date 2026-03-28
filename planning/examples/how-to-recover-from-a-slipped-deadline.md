# How to Recover from a Slipped Deadline

> Solved with `pipe(scope, priority, dependency, critical-path, cut, communicate, replan)`

A project is 3 weeks behind with only 4 weeks remaining until a committed launch date — the original plan is no longer executable as written.

---

## Step 1: scope — Establish what the plan currently contains

Before cutting anything, inventory what "done" means right now. Many slipped projects are carrying work that was never actually required for launch — gold-plating, nice-to-haves, and undiscussed scope that accumulated silently.

```
scope(
  enumerate: all_remaining_work,
  classify: [committed_to_external_stakeholders, internal_assumption, nice_to_have],
  output: honest_scope_inventory
)
→ 47 items: 18 committed, 14 internal, 15 nice-to-have
```

---

## Step 2: priority — Force a ranked ordering under explicit scarcity

With 4 weeks of capacity and 7 weeks of remaining work, priority is no longer a preference — it is a constraint. Force a ranked ordering where each item is evaluated against the goal, not against effort or recency.

```
priority(
  items: scope.committed + scope.internal,
  rank_by: [goal_criticality, dependency_count, reversibility],
  constraint: 4_weeks_capacity,
  rule: "If it doesn't affect the goal, it is not priority 1"
)
→ ranked_list with capacity line drawn at position 22
```

---

## Step 3: dependency — Redraw the dependency graph against the remaining timeline

The original dependency graph was designed for the original timeline. With a compressed window, some dependencies become blockers that weren't visible before. Re-run the graph against actual remaining capacity.

```
dependency(
  items: priority.ranked_list,
  time_horizon: 4_weeks,
  flag: [cycles, late-resolving_blockers, external_dependencies_at_risk]
)
→ dependency_graph with 3 newly-critical blockers surfaced
```

---

## Step 4: critical-path — Find the shortest valid path to done

The critical path is the sequence of dependent tasks with zero float — any delay in any node delays the end date. Identify it explicitly. Work not on the critical path is a candidate for deferral or cut.

```
critical-path(
  graph: dependency.graph,
  start: today,
  end: launch_date
)
→ path: [auth_complete → payment_integration → QA_pass → legal_review → deploy]
→ float: 0 on all nodes
→ everything_else: 2+ days float
```

---

## Step 5: cut — Make explicit decisions about what will not ship

Cutting is a planning operation, not a failure. The failure mode is pretending nothing needs to be cut while the team works overtime and quality degrades. Make cuts explicit, with named owners and a record of what was deferred.

```
cut(
  candidates: scope.items_not_on_critical_path,
  decision_by: product_lead + eng_lead,
  rule: "Cut or defer anything with float > 3 days that isn't externally committed",
  output: cut_log with [item, rationale, deferred_to, owner]
)
→ 12 items cut, 8 deferred to v1.1, 4 escalated for stakeholder decision
```

---

## Step 6: communicate — Surface the new reality to all stakeholders

A revised plan that hasn't been communicated is not a plan — it is a private hope. Tell stakeholders what changed, what was cut, and what the new commitment is. Early communication of bad news is recoverable; late surprises often aren't.

```
communicate(
  to: [executive_sponsor, customers_with_commitments, partner_teams],
  content: [what_changed, what_was_cut, new_commitment, confidence_level],
  format: "Here is what we committed to. Here is what we can deliver by [date]. Here is what moves to v1.1.",
  timing: now — not after the next sprint
)
```

---

## Step 7: replan — Rebuild the plan from the new baseline

The original plan is no longer the plan. Build a new one from today's state, with the critical path as its spine, the cut log as its scope boundary, and explicit checkpoints to detect further slippage early.

```
replan(
  baseline: today,
  scope: priority.ranked_list minus cut.cut_log,
  critical_path: critical-path.path,
  checkpoints: [week_1_review, week_2_review, launch_minus_5_days],
  buffer: explicit(2_days_at_end, not_distributed),
  output: new_executable_plan
)
→ new plan: 22 items, 4 weeks, 1 explicit buffer block, 3 checkpoints
```

---

Recovery from a slipped deadline is not about working harder — it is about making honest decisions faster. The teams that recover well are the ones that cut early and explicitly rather than late and implicitly. The cut log is not a list of failures; it is proof that the team understood its constraints and made deliberate choices rather than letting the deadline make those choices for them.
