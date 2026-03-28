# How to Plan a Product Launch

> Solved with `pipe(goal, milestone, dependency, assumption, risk, backlog, sprint, checkpoint)`

A cross-functional team has 90 days to launch a new product — marketing, engineering, design, and legal are all involved, and the unknowns outnumber the knowns.

---

## Step 1: goal — Define what "launched" actually means

Before any work begins, the word "launch" is ambiguous. Does it mean code is deployed? That customers can pay? That press coverage goes live? Resolve the ambiguity by defining the goal with explicit success criteria.

```
goal(
  outcome: "Product available for purchase to general public",
  criteria: [paying_customers_can_transact, support_team_trained, legal_approved],
  deadline: T_plus_90_days,
  owner: product_lead
)
```

---

## Step 2: milestone — Anchor the plan to irreversible checkpoints

Work backward from launch day. Identify the moments where the project crosses a threshold it cannot undo — a signed legal review, a shipped beta, a committed press date. These are not tasks; they are gates.

```
milestone([
  { name: "Beta live", day: 30, gate: 50_internal_users_active },
  { name: "Legal approved", day: 60, gate: counsel_sign_off },
  { name: "Press embargo lifted", day: 85, gate: launch_kit_delivered },
  { name: "Launch", day: 90, gate: goal.criteria_met }
])
```

---

## Step 3: dependency — Map what blocks what

Launch plans fail when teams discover late that Team A was waiting on Team B who was waiting on Team A. Expose all inter-team dependencies before work starts, not after it stalls.

```
dependency([
  design_system → engineering_implementation,
  legal_review → marketing_copy_final,
  beta_feedback → pricing_decision,
  pricing_decision → payment_integration
])
→ dependency_graph with critical path identified
```

---

## Step 4: assumption — Surface what you're taking on faith

Every plan embeds assumptions. The goal is not to eliminate them — it is to name them so that if they fail, the plan can adapt rather than collapse.

```
assumption([
  "Legal review completes within 2 weeks",
  "Beta users will be recruitable within 10 days of feature freeze",
  "Payment provider integration takes less than 5 engineering days",
  "Press interest confirmed — at least 3 outlets committed"
])
→ assumption_log with owner and review_date for each
```

---

## Step 5: risk — Identify what could prevent the goal

Risks are specific future events with probability and impact. They are not vibes. For each identified risk, decide: mitigate, accept, or contingency-plan.

```
risk([
  { event: "Legal delays past day 60", prob: 0.3, impact: "launch slips", response: mitigate(parallel_legal_pre-review) },
  { event: "Beta feedback requires feature redesign", prob: 0.2, impact: "engineering crunch", response: contingency(scope_cut_list) },
  { event: "Key engineer leaves before launch", prob: 0.15, impact: "critical path at risk", response: mitigate(knowledge_transfer_now) }
])
```

---

## Step 6: backlog — Collect all work before committing to any of it

Before assigning work to sprints, gather every known task into a single backlog. Prioritize against the milestone dependency graph — high-dependency items surface first.

```
backlog(
  items: all_known_tasks,
  prioritize_by: dependency_graph + milestone_proximity,
  rule: "Nothing enters a sprint that isn't understood well enough to estimate"
)
→ ordered_backlog with unestimated items flagged
```

---

## Step 7: sprint — Execute in bounded cycles with explicit commitments

Slice the 90 days into 2-week sprints. Each sprint has a clear goal tied to a milestone, a committed scope, and a known capacity. Partial completion is honest; hidden incompleteness is not.

```
sprint([
  { days: "1–14", goal: "Core feature complete", capacity: 3_engineers, committed: backlog.top_n(capacity) },
  { days: "15–28", goal: "Beta-ready build", capacity: 3_engineers, committed: backlog.top_n(capacity) },
  { days: "29–60", goal: "Legal + marketing content complete", ... },
  { days: "61–90", goal: "Launch execution", ... }
])
```

---

## Step 8: checkpoint — Interrogate the plan against reality at each milestone

At every milestone, run a structured checkpoint: Did assumptions hold? Did risks materialize? Is the critical path still intact? The checkpoint is where the plan is either confirmed or revised.

```
checkpoint(at: each_milestone,
  evaluate: [assumptions_violated, risks_materialized, dependency_delays],
  decision: continue | replan | escalate
)
→ revised_plan or confirmed_plan
```

---

A 90-day product launch is not a plan — it is a sequence of decisions made under progressively better information. The goal and milestones give shape; the assumptions and risks give honesty. The sprint cadence creates the forcing function for regular reality-checks, and the checkpoints are what actually prevent a bad plan from running silently to disaster.
