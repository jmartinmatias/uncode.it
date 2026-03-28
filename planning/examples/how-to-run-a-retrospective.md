# How to Run a Retrospective

> Solved with `pipe(reflect, evidence, pattern, root-cause, experiment, action, accountability)`

A team just finished a rough 2-week sprint — the release was late, two people were overwhelmed, and there was a miscommunication between engineering and design that cost 3 days.

---

## Step 1: reflect — Create a psychologically safe surface for honest input

Reflection without safety produces performed positivity. Before collecting any data, establish a norm: the retrospective is about the system and the process, not about individuals. Critique the map, not the person who drew it.

```
reflect(
  frame: "We are examining the system, not assigning blame",
  format: individual_written_input_before_group_discussion,
  prompts: [
    "What slowed us down this sprint?",
    "What created the most stress or confusion?",
    "What did we do well that we should protect?"
  ],
  output: unfiltered_team_input
)
→ 23 raw observations across 5 team members
```

---

## Step 2: evidence — Anchor the conversation in specific, observable events

Retrospectives collapse into vague complaints when they operate on feelings rather than facts. For each significant observation, demand the specific event that generated it: when, what happened, who was affected.

```
evidence(
  input: reflect.raw_observations,
  filter: "Must reference a specific event, not a general feeling",
  format: [date, event, impact_on_team_or_output],
  examples: [
    { date: "Day 6", event: "Design spec changed after engineering had started", impact: "3 days of rework" },
    { date: "Day 11", event: "Two engineers blocked on same dependency, no one knew", impact: "1.5 days idle" },
    { date: "Day 13", event: "QA found 4 regressions from an unreviewed merge", impact: "release delayed 1 day" }
  ]
)
→ evidence_log: 9 specific events with impact recorded
```

---

## Step 3: pattern — Group evidence to find the recurring structure

Individual events are noise. Patterns are signal. Group the evidence log by underlying structure — not by topic or by team, but by the type of breakdown that occurred.

```
pattern(
  input: evidence.log,
  group_by: breakdown_type,
  output: [
    { pattern: "Late-breaking spec changes", instances: 2, cumulative_impact: "4 days" },
    { pattern: "Invisible blockers not surfaced in standup", instances: 3, cumulative_impact: "2.5 days" },
    { pattern: "Unreviewed merges introducing regressions", instances: 2, cumulative_impact: "1.5 days" }
  ]
)
→ 3 patterns account for 8 of 9 evidence events
```

---

## Step 4: root-cause — Trace each pattern to its underlying cause

A pattern names what is happening. Root cause explains why it keeps happening. Without root cause, any action taken will treat symptoms and the pattern will recur.

```
root-cause(
  pattern: "Late-breaking spec changes → 4 days rework",
  method: ask_why_until_the_answer_is_structural,
  chain: [
    "Why did the spec change after engineering started?",
    "→ Design hadn't seen the engineering constraints",
    "Why hadn't design seen the constraints?",
    "→ No shared review before engineering kickoff",
    "Why is there no shared review?",
    "→ No defined handoff ceremony in our process"
  ],
  root: "No defined design-to-engineering handoff checkpoint"
)
→ structural_cause: missing process step, not individual failure
```

---

## Step 5: experiment — Propose a change as a falsifiable hypothesis

A retrospective that produces a list of "we should do better" resolutions produces nothing. Each root cause should generate exactly one experiment: a specific change with a measurable expected outcome and a defined time window.

```
experiment(
  root_cause: "No defined design-to-engineering handoff checkpoint",
  hypothesis: "Adding a 30-minute handoff review before engineering kickoff will eliminate late spec changes",
  change: "New process: design presents spec to engineering lead before any code begins",
  measure: "Count of late-breaking spec changes in next sprint",
  expected: "0 or 1 (down from 2)",
  duration: next_sprint_only — evaluate before making permanent
)
→ 3 experiments generated, one per root cause
```

---

## Step 6: action — Convert experiments into committed tasks with owners

An experiment without an owner is a wish. Convert each experiment into a concrete action: what exactly will be done, who will do it, and when it will first apply.

```
action([
  {
    experiment: "Design-to-engineering handoff review",
    task: "Product lead schedules recurring 30-min handoff ceremony before each sprint kickoff",
    owner: product_lead,
    first_applies: next_sprint_planning,
    added_to: team_process_doc + sprint_calendar
  },
  {
    experiment: "Blocker visibility in standup",
    task: "Add explicit blocker check-in as first item in daily standup format",
    owner: eng_lead,
    first_applies: tomorrow
  },
  {
    experiment: "Required review before merge to main",
    task: "Enable branch protection rule: 1 required review before merge",
    owner: platform_engineer,
    first_applies: today
  }
])
```

---

## Step 7: accountability — Close the loop at the next retrospective

Actions without accountability decay. At the next retrospective, the first agenda item is: did the experiments run? Did they produce the expected result? This step is what distinguishes a team that learns from a team that performs learning.

```
accountability(
  at: next_retrospective,
  review: [did_actions_run, evidence_on_each_experiment, keep_or_drop_or_evolve],
  output: [
    { experiment: "Handoff review", ran: true, late_spec_changes: 0, decision: keep },
    { experiment: "Blocker check-in", ran: partially, blockers_surfaced_earlier: unclear, decision: run_again },
    { experiment: "Branch protection", ran: true, regressions_from_unreviewed_merges: 0, decision: make_permanent }
  ]
)
→ learning_loop: each retrospective feeds evidence into the next
```

---

The retrospective is only as valuable as the specificity of its inputs and the accountability of its outputs. Vague retrospectives produce comfort; specific ones produce change. The evidence log and the action owner are the two artifacts that determine whether this was a real retrospective or a 45-minute team therapy session.
