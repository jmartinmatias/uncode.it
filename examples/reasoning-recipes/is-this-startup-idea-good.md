# Is This Startup Idea Good?

> Solved with `pipe(identity, guard, clone, split, map, circuit-breaker, reduce, fallback)`

---

## Step 1 — `identity`
*State the idea exactly as it is. No embellishment.*

Write it in one sentence:

> "[WHO] has [PROBLEM] because [ROOT CAUSE]. We solve it by [MECHANISM] and charge [MODEL]."

If you can't fill this in, you don't have an idea yet. You have a vibe.

---

## Step 2 — `guard`
*Kill it early if it should die early.*

Hard disqualifiers — if ANY fail, stop here:
- [ ] Have you talked to 5+ people who have this problem? (Not friends. Strangers.)
- [ ] Would they pay for a solution? (Not "would they use" — would they PAY.)
- [ ] Can you build a v1 in under 3 months with your current skills?
- [ ] Is this a painkiller (must-have) or a vitamin (nice-to-have)?

**Vitamin + no paying users = `nothing`.** Move on.

---

## Step 3 — `clone`
*Duplicate the idea to test destructively without losing the original.*

Create two copies:
- **Clone A**: The optimistic version (everything goes right)
- **Clone B**: The pessimistic version (everything goes wrong)

Reason about both. If Clone B still has a path to survival, the idea is robust.

---

## Step 4 — `split`
*Evaluate through 4 independent lenses simultaneously.*

| Lens | Question | Method |
|------|----------|--------|
| **Market** | How many people have this problem? | TAM/SAM/SOM in 5 min |
| **Moat** | Why can't someone copy this in a weekend? | List your unfair advantages |
| **Timing** | Why NOW and not 5 years ago? | Name the enabling change |
| **You** | Why are YOU the person to build this? | Founder-market fit |

---

## Step 5 — `map`
*Score each lens the same way.*

For each: Strong (3), Decent (2), Weak (1), Non-existent (0)

```
Market:  3  — Millions of people have this problem
Moat:    1  — No real defensibility yet
Timing:  2  — Remote work created the need
You:     2  — Domain expertise but no distribution
```

---

## Step 6 — `circuit-breaker`
*Pattern-match against known failure modes.*

Check against the startup graveyard:
- Solution looking for a problem? → **OPEN** (stop)
- Marketplace with no supply strategy? → **OPEN**
- "Uber for X" without Uber's network effects? → **OPEN**
- Building for yourself, market of one? → **OPEN**
- Has this exact thing been tried 3+ times and failed? → **HALF-OPEN** (test one more assumption)

If the circuit opens, don't pivot — abandon. Pivoting from a fundamentally broken thesis wastes years.

---

## Step 7 — `reduce`
*Collapse to a decision.*

| Lens | Score |
|------|-------|
| Market | 3 |
| Moat | 1 |
| Timing | 2 |
| You | 2 |
| **Total** | **8/12** |

Scoring guide:
- **10-12**: Rare. Start immediately.
- **7-9**: Promising. Validate the weakest lens before committing.
- **4-6**: Risky. Only proceed if you can fix the 0s and 1s.
- **0-3**: Walk away.

---

## Step 8 — `fallback`
*If the idea fails validation, don't waste the research.*

```
fallback(
  this_idea,
  adjacent_idea_from_customer_interviews,
  the_problem_itself_reframed,
  consulting_in_this_domain_while_you_search
)
```

Every failed idea produces:
- 5+ customer conversations (reusable)
- One market you now understand (reusable)
- One set of assumptions proven wrong (valuable)

The `fallback` isn't starting over. It's composing forward.

---

## The Composed Result

```
pipe(
  identity("state it in one sentence"),
  guard(talked_to_users, will_pay, can_build, painkiller),
  clone(optimistic, pessimistic),
  split(market, moat, timing, founder_fit),
  map(score_0_to_3),
  circuit_breaker(known_failure_patterns),
  reduce(total_score),
  fallback(adjacent_idea, reframe, consult)
)
```

**Time to complete**: 2 hours with honest answers. Saves you 2 years with dishonest ones.

---

*Built with [uncode.it](https://github.com/jmartinmatias/uncode.it) reasoning patterns.*
