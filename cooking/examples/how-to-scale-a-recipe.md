# How to Scale a Recipe

> Solved with `pipe(ratio, measure, heat, time, texture, adjust, test)`

You need to scale a layer cake recipe from 4 servings to 40 — a 10x increase that exposes everything the original recipe assumed but never said.

---

## Step 1: ratio — Distinguish what scales from what does not

Before touching a single measurement, classify every ingredient by its scaling behavior. Structural ingredients (flour, eggs, fat) scale linearly. Leavening agents (baking powder, baking soda) do not — they scale sub-linearly because their reaction is a ratio of surface area to volume, not mass to mass. Flavor compounds (vanilla, salt, spices) scale logarithmically — you never need 10x the vanilla.

```
ratio(
  linear: [flour, butter, sugar, eggs],         // scale × 10
  sub_linear: [baking_powder, baking_soda],     // scale × 6–7, not × 10
  logarithmic: [vanilla, salt, spice],           // scale × 4–5, not × 10
)
→ scaling_map
```

---

## Step 2: measure — Apply the scaling map precisely

Apply each multiplier from the scaling map. Do not round aggressively — at 10x scale, a rounding error on leavening is the difference between a risen cake and a brick. Use a digital scale; volume measurements lose precision at scale.

```
measure(
  scaling_map,
  flour:         500g → 5000g,
  butter:        250g → 2500g,
  baking_powder: 10g  → 68g,    // ×6.8, not ×10
  vanilla:       5ml  → 20ml,   // ×4
  salt:          4g   → 18g     // ×4.5
)
→ scaled_quantities
```

---

## Step 3: heat — Recalculate oven temperature and pan configuration

A single 4-serving cake fits in one 20cm tin. At 10x, you have multiple large pans or a sheet pan configuration. Larger pans trap more heat at the edges relative to the center; they also take longer to come to temperature. The original baking temperature is likely too high for larger pans — reduce by 10–15°C to allow the center to set before the edges overbake.

```
heat(
  original_temp: 180°C,
  pan_adjustment: -12°C,         // larger mass, longer heat travel to center
  adjusted_temp: 168°C,
  distribution: multiple_pans_vs_single_sheet
)
→ heat_configuration_for_scale
```

---

## Step 4: time — Recalculate bake duration

Time does not scale with volume. A cake 3× thicker than the original needs roughly 1.5× the time, not 3× — heat penetrates by diffusion, which follows a square root relationship with distance, not a linear one. The original 35-minute bake does not become 350 minutes; it becomes approximately 50–60 minutes.

```
time(
  original: 35min,
  scaling_model: sqrt(volume_ratio) × calibration_factor,
  adjusted: 52min,
  test_signal: "toothpick_clean + internal_temp_95°C"
)
→ adjusted_bake_time
```

---

## Step 5: texture — Monitor the structural signals during baking

At scale, visual cues from the original recipe no longer apply at the same timing. The "golden top" signal appears earlier relative to doneness in a large pan. Use texture and temperature as the primary signals: internal temperature, spring-back on press, and clean toothpick — not appearance and not the clock.

```
texture(
  monitors: [internal_temp(95°C), spring_back(center), toothpick(clean)],
  reject: visual_color_as_primary_signal,
  rationale: "large_pans_brown_surface_before_center_sets"
)
→ doneness_confirmed_by_structure_not_appearance
```

---

## Step 6: adjust — Correct for what the first scaled batch reveals

The first 10x batch is a test, not a product. Run it, taste it, cut it. Is the center underbaked? Reduce temperature further and extend time. Is the leavening off — too flat or too domed? Adjust the baking powder ratio. Did the vanilla disappear? Increase the logarithmic floor.

```
adjust(
  first_batch_results: { center: "slightly_underdone", leavening: "correct", flavor: "vanilla_faint" },
  corrections: {
    time: +5min,
    vanilla: 20ml → 24ml
  }
)
→ adjusted_scaled_recipe_v2
```

---

## Step 7: test — Validate the corrected version before full production

Bake one more scaled batch with the corrections applied. This batch is the validation run — it either confirms the recipe is stable at scale or surfaces further adjustments. Only after a clean test batch does the recipe become a production specification.

```
test(adjusted_scaled_recipe_v2)
→ Ok("10× layer cake: stable structure, flavor-accurate, production-ready")
→ or Err("leavening still off → return to Step 6")
```

---

Scaling is not multiplication. It is re-derivation. A recipe written for 4 servings encodes assumptions about pan size, heat travel distance, leavening surface-area ratios, and flavor concentration that were never made explicit because they did not need to be. At 10× scale, every hidden assumption becomes a failure mode. The scaling map in Step 1 is the document the original recipe never wrote.
