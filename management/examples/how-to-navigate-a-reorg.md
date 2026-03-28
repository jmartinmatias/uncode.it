# How to Navigate a Reorg

> Solved with `pipe(context, communicate, ask, trust, priority, clarify, stability)`

Your team is being merged with another engineering group under a new shared manager — reporting lines, project ownership, and team identity are all undefined, and people are starting to make plans based on rumors.

---

## Step 1: context — Get as much signal as you can before you speak

Before communicating anything to your team, exhaust your access to real information. Talk to your manager, skip-level if necessary, HR if relevant. You will not get everything. Know what is confirmed, what is likely, what is unknown, and what is being decided. The map you draw for your team should be honest about its own gaps.

```
context(
  source: [direct_manager, hr, reorg_announcement],
  classify: {
    confirmed: ["two teams merge under single EM by end of quarter"],
    likely: ["project portfolios stay separate initially"],
    unknown: ["individual role changes", "team name", "tooling"],
    being_decided: ["IC reporting lines"]
  }
)
→ manager holds a partial but honest map — not a spin, not a silence
```

---

## Step 2: communicate — Tell the team what you know before they hear it elsewhere

Silence is not neutral. When people are uncertain, they will fill the vacuum with the worst interpretation available. Your job is not to reassure them that everything is fine — it is to be the most reliable source of information about what is actually happening, including the limits of what you know.

```
communicate(
  audience: team,
  content: context_map_from_step_1,
  timing: before_rumor_fills_the_gap,
  tone: honest_not_performed_calm,
  include: "here is what I don't know yet, and when I expect to know it"
)
→ team learns: their manager is the person who tells them things, even hard things
```

---

## Step 3: ask — Find out what your team actually needs to know

Different people are afraid of different things. One engineer is worried about their project being cancelled. Another is worried about their relationship with their new manager. A third is thinking about leaving. You will not know which unless you ask. Generic reassurance does not reach specific fears.

```
ask(
  team,
  individual: true,
  questions: [
    "What's your biggest concern right now?",
    "What do you need from me to feel stable over the next few weeks?",
    "Is there anything you're considering that I should know about?"
  ]
)
→ map(individual_concerns) reveals what the generic announcement missed
```

---

## Step 4: trust — Be consistent when behavior is being watched most closely

During a reorg, your team is running a trust calibration: they are watching whether you behave the same way under uncertainty as you did under stability. If you become less available, less honest, or more political — they notice. Trust is built during normal times and tested during this one. Show up the same way.

```
trust(
  team,
  signals: [
    availability: unchanged,
    honesty: still_tells_them_what_he_knows,
    advocacy: still_fights_for_their_interests_in_rooms_they_cant_enter
  ],
  test_condition: uncertainty_is_high,
  not: retreat into your_own_anxiety
)
→ team calibrates: this person is reliable when things are unclear
```

---

## Step 5: priority — Help people know what to work on when direction is fuzzy

One of the most disorienting parts of a reorg is not knowing whether current work still matters. Projects may be redundant. Priorities may shift. Until they do, the default should be to keep working — but your team needs you to say that explicitly, or they will stall waiting for clarity that may not come for weeks.

```
priority(
  scope: current_quarter_work,
  decision: "continue current commitments unless I tell you otherwise",
  rationale: "reorgs take time to settle; we don't stop shipping while they do",
  revisit_trigger: "when new structure is confirmed and ownership is defined"
)
→ team has permission to work, not just permission to wait
```

---

## Step 6: clarify — Get decisions made that are blocking your team

Some things your team needs cannot be resolved by communication or trust — they require actual decisions by the people above you. Your job is to identify which blockers require escalation, make them specific and crisp, and push for resolution rather than accepting "we'll figure it out later" as an answer.

```
clarify(
  blockers: [
    "who owns the API migration after merge?",
    "does the new EM expect changes to our sprint cadence?",
    "what happens to the roadmap commitments we've already made to product?"
  ],
  owner: manager,
  escalation_path: skip_level_if_unresolved_in_2_weeks,
  not: "just wait and see"
)
→ decisions get made because someone is asking for them specifically
```

---

## Step 7: stability — Protect the team's ability to do good work

Stability during a reorg is not pretending nothing is happening. It is actively reducing the noise that reaches your team so they can still do the work they care about. Shield them from every political conversation they don't need to be in. Keep the rituals that signal normalcy. Give them wins they can point to.

```
stability(
  team,
  actions: [
    filter(political_noise: high → stays_with_manager),
    maintain(rituals: [retro, 1:1s, demo]),
    surface(wins: in_progress_despite_uncertainty)
  ],
  purpose: "people do their best work when they feel they can"
)
→ team ships during the reorg instead of being consumed by it
```

---

The temptation during a reorg is to manage upward — to focus energy on positioning, visibility, and the new structure. Your team will notice if you do. The pipe above runs in the other direction: information flows down, blockers flow up, and the manager's primary job during the uncertainty is to be the most stable thing in it.
