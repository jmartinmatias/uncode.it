# How to Rescue a Broken Sauce

> Solved with `pipe(fat, acid, heat, emulsify, ratio, salt, taste, adjust)`

The hollandaise broke mid-service — fat separated from liquid, leaving a greasy puddle and an unusable sauce.

---

## Step 1: taste — Diagnose before you act

Before reaching for any ingredient, taste and observe. Is the sauce grainy or oily? Does it smell scorched? Is any emulsion structure still present, or has it fully separated? The tasting step tells you whether this is a temperature failure, a ratio failure, or a contamination failure.

```
taste(broken_sauce)
→ { texture: "oily-grainy", temperature: "too_hot", emulsion: "fully_broken" }
```

---

## Step 2: heat — Stabilize temperature first

Emulsification cannot happen outside a narrow temperature window. Before rebuilding, remove the sauce from the heat source and let it cool to the target zone. Attempting to re-emulsify a too-hot sauce guarantees a second break.

```
heat(broken_sauce, target: 60–65°C)
→ sauce_at_stable_temperature
```

---

## Step 3: fat — Assess what you have

Inventory the broken sauce. The fat (clarified butter) has separated and pooled. You are not starting from zero — the emulsifiers (egg yolk lecithin) are still present in the aqueous phase. The fat is still usable. Do not discard it.

```
fat(broken_sauce)
→ { phase: "separated", emulsifiers: "present_in_liquid", volume: "recoverable" }
```

---

## Step 4: ratio — Calculate what is needed to rebuild

A stable hollandaise requires roughly 1 yolk per 80–90g of clarified butter. Measure what you have. If the ratio is off — too much fat per yolk — the emulsion will break again even if your technique is perfect.

```
ratio(egg_yolk, clarified_butter)
→ 1 : 85g  // within stable range; no new yolk needed
```

---

## Step 5: emulsify — Rebuild with a fresh nucleus

Start a new emulsification nucleus: one teaspoon of warm water in a clean bowl. Add the broken sauce's aqueous phase (which still holds the lecithin). Whisk to form a base, then add the separated fat drop by drop — exactly as if starting fresh. The existing emulsifiers do the work; your job is to reintroduce fat at a controlled rate.

```
emulsify(
  nucleus: warm_water + aqueous_phase,
  fat: separated_butter,
  rate: drop_by_drop → thin_stream_when_stable
)
→ re-emulsified_sauce
```

---

## Step 6: acid — Restore brightness and stability

Emulsified sauces need acid both for flavor and for structural stability. A squeeze of lemon juice or a reduction of white wine vinegar lowers the pH, which tightens the emulsion and cuts through the richness of the fat.

```
acid(re-emulsified_sauce, lemon_juice, amount: 5ml)
→ sauce_with_structural_acid_balance
```

---

## Step 7: salt — Season to reveal

Salt does not add flavor — it reveals the flavor that is already there. Season the rebuilt sauce and taste immediately. Salt will confirm whether the sauce is in balance or whether a correction is still needed.

```
salt(sauce_with_structural_acid_balance, amount: to_taste)
→ sauce_with_revealed_flavor_profile
```

---

## Step 8: adjust — Close the loop

One final taste. Adjust acid, salt, or temperature as needed. The sauce is done when no single element dominates — when butter, egg, acid, and salt are indistinguishable from each other.

```
adjust(seasoned_sauce, [acid, salt, heat])
→ Ok("hollandaise restored, service-ready")
```

---

A broken sauce is not a failure — it is information. The break told you the temperature was wrong, and the ratio check confirmed the yolk count was sufficient. The rescue process is just diagnosis followed by controlled recomposition. Every primitive you applied on the way down is the same primitive you apply on the way back up.
