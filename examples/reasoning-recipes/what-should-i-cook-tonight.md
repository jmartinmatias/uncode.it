---
reviewed: 2026-03-28
---

# What Should I Cook Tonight?

> Solved with `pipe(guard, flavor-profile, substitute, timing, result)`

It's 6pm. You open the fridge and find: chicken thighs, half a lemon, a few garlic cloves, some wilted spinach, chicken stock, arborio rice, a cup of white wine, and 45 minutes. Two options come to mind: risotto or roast chicken. Which one?

This is not a taste question — it's a constraint satisfaction problem. The reasoning primitives make the constraints explicit and let the decision emerge from them.

---

## Step 1: guard — Check constraints before committing

Before evaluating either dish, validate that the basic conditions for cooking are met. A guard applied early saves 40 minutes of failed execution.

```
guard(
  inputs: {time: 45min, ingredients: pantry_above, skill: intermediate},
  conditions: [
    time_sufficient_for_dish?,
    have_core_ingredients?,
    have_required_equipment?
  ]
)
```

The guard catches impossible options before they waste time. Roast chicken at 425°F takes 50-55 minutes for thighs plus 5-10 minutes rest — **this fails the 45-minute guard immediately**. Risotto at 25-30 minutes of active cooking passes. Guard has done its job: one option eliminated before any further reasoning.

```
guard(roast_chicken, time=45min) → Err("roast chicken needs 55+ min — fails timing constraint")
guard(risotto, time=45min) → Ok(proceed)
```

---

## Step 2: flavor-profile — Understand what each dish would produce

Even though the guard eliminated roast chicken, flavor-profile is still useful — it tells you what you're committing to with risotto, and whether the available ingredients can produce the dish you want.

```
flavor-profile(
  ingredients: [chicken_thighs, arborio_rice, chicken_stock, white_wine, garlic, lemon, spinach],
  techniques: [sear_chicken, sweat_aromatics, toast_rice, add_wine, add_stock_incrementally, finish_with_butter]
)
→ {
    dominant: umami (stock) + richness (chicken fat + butter finish),
    supporting: acid (wine reduction + lemon), aromatic (garlic),
    texture: creamy + slight bite (al dente rice),
    gap: none — spinach adds color, iron, slight earthiness; works in last 5 min,
    verdict: coherent profile, all ingredients contribute positively
  }
```

The spinach was in question — wilted spinach in risotto is actually ideal, since it wilts further into the dish gracefully. No gap, no conflict. Profile confirmed.

---

## Step 3: substitute — Check for missing components

Risotto traditionally uses Parmesan for the finish. You have none. Apply substitute to determine if the dish can still succeed.

```
substitute(
  missing: parmesan,
  role: "umami depth + fat + binding agent for creaminess",
  pantry: [butter, lemon],
  fallback_chain: [parmesan → pecorino → aged cheddar → butter_only_finish]
)
```

No aged cheese available. Does the butter-only finish hold? Partially — it provides fat and creaminess but loses the umami depth and salt contribution. Compensate: use more chicken stock reduction for umami, and season more aggressively at the end. The dish is adapted, not failed.

```
substitute(parmesan) → Ok(butter_only_finish, note="increase stock reduction for umami depth; season aggressively")
```

---

## Step 4: timing — Model the execution timeline

With the dish confirmed, model the execution to verify it fits the window.

```
timing(
  target_service: 6:45pm,
  dishes: [chicken_risotto],
  timeline: {
    sear_chicken_thighs:     6:00 - 6:08  (8 min, high heat both sides),
    set_chicken_aside:       6:08          (chicken finishes in residual heat),
    sweat_garlic:            6:08 - 6:10  (2 min),
    toast_rice:              6:10 - 6:12  (2 min),
    add_wine_reduce:         6:12 - 6:15  (3 min),
    add_stock_incrementally: 6:15 - 6:35  (20 min, 4-5 additions),
    add_spinach_and_lemon:   6:35 - 6:37  (2 min, last addition),
    finish_with_butter:      6:37 - 6:39  (2 min),
    slice_chicken_on_top:    6:39 - 6:42  (3 min),
    plate:                   6:42 - 6:45  (3 min)
  }
)
→ Ok(fits_window: 45min total, service at 6:45)
```

Timing passes. The chicken seared first rests while the risotto cooks — the rest time is built into the risotto's cooking window.

---

## Step 5: result — Commit to a decision

```
result(
  decision: chicken_thigh_risotto_with_spinach_and_lemon,
  reasoning: "Roast chicken failed timing guard. Risotto passes all guards —
              timing, ingredients, substitution (no parmesan → butter finish + aggressive seasoning).
              Flavor profile is coherent: rich, umami, acid-bright from lemon finish.",
  notes: [
    "Sear chicken first — it rests while risotto cooks",
    "Add spinach in last 5 min — wilted is fine",
    "No parmesan: compensate with extra stock reduction and season aggressively at end",
    "Finish with lemon after butter — acid lifts the richness"
  ]
)
→ Ok(chicken_thigh_risotto)
```

---

## Key Insight

Cooking decisions are constraint satisfaction problems. The guard catches impossible options before you waste time profiling them; flavor-profile reveals the best achievable outcome with available ingredients; substitute handles gaps in the ingredient list; timing validates that execution fits the window. The answer isn't "what sounds good" — it's "what passes all the guards."

The mistake most people make is skipping directly from "what do I have?" to "what should I make?" The reasoning chain — guard first, then profile, then substitute, then timing — surfaces the real constraints and makes the decision automatic.
