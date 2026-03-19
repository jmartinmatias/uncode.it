# Should I Quit My Job?

> Solved with `pipe(guard, split, map, reduce, circuit-breaker, flip, not)`

---

## Step 1 — `guard`
*Validate preconditions before reasoning further.*

Before analyzing anything, check:
- [ ] Am I thinking clearly, or am I reacting to a bad week?
- [ ] Do I have at least 3 months of runway (savings)?
- [ ] Is this a recurring thought (>3 months) or a spike?

**If any guard fails → `defer`.** Come back in 2 weeks. Don't make permanent decisions on temporary emotions.

---

## Step 2 — `split`
*Send the same question to multiple independent analyses.*

Fork into 5 parallel tracks — each evaluates the SAME situation but through a different lens:

| Track | Lens | Question |
|-------|------|----------|
| A | Money | Am I paid fairly? Could I earn more? |
| B | Growth | Am I learning? Will I be more valuable in 1 year? |
| C | People | Do I respect my manager? Do I like my team? |
| D | Energy | Do Sundays feel heavy? Do I dread Mondays? |
| E | Mission | Does this work matter to me? Would I do it for less? |

---

## Step 3 — `map`
*Apply the same scoring to every track.*

For each track, score 1-10:
- **Current state**: How is it right now?
- **Trajectory**: Getting better or worse over the last 6 months?
- **Control**: Can I change this without leaving?

```
Track A (Money):     Current: 6  Trajectory: →  Control: Low
Track B (Growth):    Current: 3  Trajectory: ↓  Control: Medium
Track C (People):    Current: 8  Trajectory: →  Control: Low
Track D (Energy):    Current: 4  Trajectory: ↓  Control: Low
Track E (Mission):   Current: 5  Trajectory: ↓  Control: Low
```

---

## Step 4 — `reduce`
*Synthesize into a single signal.*

Weighted average (your weights — adjust to your values):

| Track | Weight | Score | Weighted |
|-------|--------|-------|----------|
| Money | 2 | 6 | 12 |
| Growth | 3 | 3 | 9 |
| People | 2 | 8 | 16 |
| Energy | 3 | 4 | 12 |
| Mission | 2 | 5 | 10 |
| **Total** | **12** | | **59/120 = 4.9/10** |

---

## Step 5 — `circuit-breaker`
*Have I been here before?*

Check your history:
- Is this the 3rd+ time you've done this analysis and stayed?
- Did the things you hoped would change actually change?
- Are you "retrying" a situation that has systemically failed?

**If yes → the circuit is open.** Stop analyzing. The pattern is clear. You've given it enough chances.

**If no → `retry`.** Give it one more defined period (e.g., 3 months) with specific conditions for re-evaluation.

---

## Step 6 — `flip`
*Reverse the question to test for bias.*

Instead of "Should I quit?", ask:

> **"If I were unemployed right now, would I apply for this exact job?"**

If the answer is no — you're staying out of inertia, not choice.

---

## Step 7 — `not`
*What does the opposite tell you?*

List the reasons to STAY. If you can't find 3 strong ones that aren't about fear, you already have your answer.

---

## The Composed Result

```
pipe(
  guard(emotional_stability, financial_runway, recurring_thought),
  split(money, growth, people, energy, mission),
  map(score_current_trajectory_control),
  reduce(weighted_average),
  circuit_breaker(have_i_been_here_before),
  flip("would I apply for this job today?"),
  not("list reasons to stay")
)
```

**Output**: A decision that accounts for emotions, finances, multiple dimensions, historical patterns, perspective bias, and inertia. Not a gut feeling. Not a spreadsheet. A composed thought.

---

*Built with [uncode.it](https://github.com/jmartinmatias/uncode.it) reasoning patterns.*
