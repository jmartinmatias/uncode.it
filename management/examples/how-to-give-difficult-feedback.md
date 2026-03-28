# How to Give Difficult Feedback

> Solved with `pipe(feedback, evidence, impact, ask, listen, agreement, accountability)`

A senior engineer is technically excellent but consistently dismissive in cross-team meetings — interrupting, talking over junior engineers, visibly checking out when others present — and it's eroding the team's willingness to speak up.

---

## Step 1: feedback — Make the decision to deliver it

Difficult feedback avoided is a decision with consequences. If the behavior continues, two things happen: the team learns that the manager tolerates it, and the engineer misses the chance to change before it becomes a career-limiting pattern. Deciding to give the feedback is the first operation — do not outsource it to "hoping they figure it out."

```
feedback(
  recipient: senior_engineer_daniel,
  type: behavioral,
  delivery: direct_conversation,
  not: email, not: hint, not: "the team noticed"
)
→ conversation scheduled, 1:1, no audience
```

---

## Step 2: evidence — Bring specifics, not impressions

Vague feedback is unfalsifiable and therefore unusable. "You can be dismissive" gives Daniel nothing to act on. Evidence means specific observable behaviors with time and place — not a character assessment, not a pattern label, not other people's feelings stated as facts.

```
evidence(
  behavior: [
    "Tuesday's roadmap sync: interrupted Leon twice before he finished his point",
    "Last Thursday's demo: visibly on laptop while the platform team presented",
    "Sprint retro: responded to Ana's suggestion with 'that's not how it works' before she finished"
  ],
  scope: last_3_weeks,
  not: "you always", not: "people think", not: "your attitude"
)
→ daniel has concrete instances to examine, not a verdict to accept or reject
```

---

## Step 3: impact — Connect the behavior to what it costs

Behavior without impact is a preference, not a feedback conversation. Name what the behavior is actually doing to the system: not "it bothers people" but what is specifically not happening as a result. Impact stated clearly makes the case without requiring agreement on intent.

```
impact(
  behavior: dismissive_in_meetings,
  effect: [
    "junior engineers have stopped raising blockers in syncs",
    "cross-team leads now pre-filter what they bring to the group",
    "retro has become a place where only Daniel speaks"
  ],
  not: character_judgment,
  not: assumed_intent
)
→ "I'm not saying you mean to do this. I'm saying this is what happens when you do."
```

---

## Step 4: ask — Invite his perspective before drawing conclusions

You've stated what you observed and what it costs. Before moving to solutions, ask what Daniel sees. This is not performance — it may genuinely change what you do next. He may not know the behavior is happening. He may be under pressure you can't see. The answer will tell you whether this is a blind spot, a skill gap, or a choice.

```
ask(daniel, question: "I want to understand what's going on from your side. What do you notice about how you show up in these conversations?")
→ possible: "I had no idea I was coming across that way."
→ possible: "I've been frustrated with the quality of the work and it's leaking out."
→ possible: silence — which is also signal
```

---

## Step 5: listen — Hear it without collapsing the feedback

Whatever Daniel says, you have to actually hear it — and keep the feedback standing. Listening does not mean accepting that the behavior is fine because he had reasons. It means taking in the full picture before deciding what to do with it. The two things can coexist: his situation is real and the impact on the team is real.

```
listen(daniel, mode: genuine, constraint: feedback_remains_valid)
→ "That context is helpful — and the impact I described is still happening."
→ not: "oh, well if that's why then it's okay"
→ not: doubling down without absorbing what he said
```

---

## Step 6: agreement — Name what changes, not what should change

Don't end with a lecture. End with a concrete agreement about what Daniel will do differently — specific enough to be observed, not so prescriptive that it removes his agency. The agreement makes the feedback actionable and creates the shared reference for what you're both watching.

```
agreement(
  agent: daniel,
  change: [
    "let others finish before responding in cross-team meetings",
    "laptop closed when other teams present",
    "in retros, ask a question before offering a counter-position"
  ],
  horizon: 30_days,
  mutual: manager_will_name_it_in_the_moment_if_it_happens_again
)
→ explicit, bilateral, time-bounded
```

---

## Step 7: accountability — Follow through, both ways

Accountability here runs in both directions. If Daniel changes and you don't acknowledge it, you've taught him that the feedback was punitive, not developmental. If he doesn't change and you don't follow up, you've taught the team the same thing the original behavior taught them: it's allowed here.

```
accountability(
  daniel: behavior_change_in_30_days,
  manager: acknowledge_improvement_explicitly,
  fallback: if_no_change → formal_performance_conversation,
  review_at: 30_day_checkin
)
→ loop closed, consequences are known, improvement is possible
```

---

The failure mode of this entire pipe is softening the evidence in Step 2 to the point where Daniel doesn't recognize himself in it — and then wondering why nothing changed. Specificity is not unkind. It is the only form of feedback that gives the other person a real chance.
