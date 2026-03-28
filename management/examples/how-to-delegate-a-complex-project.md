# How to Delegate a Complex Project

> Solved with `pipe(delegate, context, authority, checkpoint, feedback, trust, result)`

You've identified a high-potential IC to lead a cross-functional initiative — but handing them the ticket and walking away will produce either dependency or failure, not growth.

---

## Step 1: delegate — Assign the outcome, not the method

Delegation is `apply`: you're handing a function — the person — a specific input to operate on. The critical distinction is that you're assigning the result to achieve, not the steps to take. If you describe the steps, you haven't delegated; you've created a remote-controlled hand.

```
delegate(
  agent: engineer_maya,
  work: cross_functional_initiative,
  unit: outcome,   // not task list
  not: prescribe_method
)
→ maya is responsible for the result, not the compliance with your approach
```

---

## Step 2: context — Transfer what you know that they don't

Your mental model contains information that isn't in any document: why this initiative exists, which stakeholders are politically sensitive, what's been tried before, what the actual success criteria are versus the stated ones. Transfer all of it. Context is the difference between someone executing and someone deciding well.

```
context(
  initiative: why_it_exists,
  stakeholders: map(sensitivity: high → [VP_product, finance_lead]),
  history: "we tried this in Q3, stalled on legal sign-off",
  success: actual_vs_stated
)
→ maya can make decisions you would have made, without asking you first
```

---

## Step 3: authority — Scope what she can decide unilaterally

Delegation without authority is theater. Define — explicitly, in writing — what Maya can decide without escalating: budget range, team time she can request, which decisions require your sign-off. Ambiguous authority creates a person who either stalls waiting for approval or overreaches and damages trust.

```
authority(
  agent: maya,
  can_decide: [timeline, team_asks_under_3_days, vendor_choices_under_10k],
  must_escalate: [headcount, roadmap_changes, external_announcements],
  scope: in_writing
)
→ maya knows the edge of her decision space without asking you every time
```

---

## Step 4: checkpoint — Build in visibility without control

Set checkpoints before the project starts — not as surveillance, but as designed feedback loops. The checkpoint is a scheduled moment to exchange signal: what has she learned, what has changed, what does she need from you. It is not a progress report for you; it is a recalibration moment for her.

```
checkpoint(
  cadence: biweekly,
  format: "what changed, what's unclear, what do you need from me",
  owner: maya,
  not: status_report_for_manager
)
→ early signal surfaces before problems compound
```

---

## Step 5: feedback — Give input on approach, not just outcome

Between checkpoints, feedback flows on the process — how she's reading the stakeholders, how she's scoping the work, where her reasoning has gaps. This is not correction; it's the experienced perspective she doesn't yet have. Withholding it in the name of autonomy is abdication.

```
feedback(
  agent: maya,
  type: process_level,
  timing: before_decisions_calcify,
  example: "the way you framed the ask to finance will put them on defense — here's why"
)
→ maya's judgment improves in real time, not only in retrospect
```

---

## Step 6: trust — Stay out of decisions you've already delegated

Every time you override a decision you handed to Maya, you retract a piece of the delegation and teach her that your approval is the actual requirement. Trust is operationalized by not taking back decisions when you'd have done it differently — only when she's operating outside her authority or heading toward real damage.

```
trust(
  agent: maya,
  condition: decision_within_authority_scope,
  intervention_threshold: real_harm or authority_breach,
  not: "I would have done it differently"
)
→ maya develops judgment by exercising it, not by watching you exercise it
```

---

## Step 7: result — Evaluate the outcome, not the method

When the initiative lands, evaluate against the result defined in Step 1. Not against how you would have done it. Separate outcome quality from process preference. If the result is good and the method was different from yours, that's a successful delegation — and evidence your mental model was not the only valid one.

```
result(initiative)
→ Ok("initiative shipped, two stakeholders adopted, timeline hit")
→ evaluate(against: original_outcome, not: against_managers_approach)
→ debrief(maya, what_worked, what_she_would_do_differently)
```

---

Delegation fails most often not at Step 1 but at Step 6 — the manager reclaims the decision when it gets uncomfortable. The pipe above is designed so that every earlier step reduces the chance of that happening: when context is transferred, authority is scoped, and checkpoints are in place, staying out of decisions becomes possible rather than just aspirational.
