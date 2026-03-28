# How to Batch for a Party

> Solved with `pipe(ratio, scale, dilution, batch, chill, ice, time, serve)`

An event requires 40 cocktails served simultaneously — there is no time or setup for individual shaking, so the entire volume must be pre-batched and ready to pour.

---

## Step 1: ratio — Start from the single-serving spec

Batching begins with a locked single-serving ratio. Do not batch a recipe that isn't already dialed in. The ratio is the unit of truth; everything else is multiplication. An unbalanced single serving becomes an unbalanced 40-serving disaster.

```
ratio(daiquiri_spec, rum:lime:simple, 2oz : 0.75oz : 0.75oz)
→ confirmed_single: { total_liquid: 3.5oz, pre_dilution }
```

---

## Step 2: scale — Multiply by servings with overage

Scale by the number of servings, then add 10% overage for spillage, tasting, and variance. Round to the nearest clean measurement for ease of production. Never batch the exact count — you will always need more.

```
scale(ratio, servings: 40, overage: 0.10)
→ {
    rum: 88oz (2.75 liters),
    lime_juice: 33oz (just over 1 liter),
    simple_syrup: 33oz (just over 1 liter),
    total_liquid: 154oz pre_dilution
  }
```

---

## Step 3: dilution — Pre-dilute deliberately

When shaking individual cocktails, dilution happens in the shaker. In a batch, there is no shaker. You must add water manually — and the calculation must be precise. Under-diluted batches taste hot and harsh; over-diluted batches taste thin and dead.

```
dilution(pre_dilute, target: 20pct_by_volume)
→ add 38.5oz water to batch
→ total_batch_volume: ~192oz (approximately 6 liters)
note: adjust downward if serving over crushed ice (adds more dilution at pour)
```

---

## Step 4: batch — Combine in correct order

Combine ingredients in the right order: spirits first, then modifiers, then syrups, then citrus last. Citrus oxidizes fastest; it goes in last and the batch is sealed immediately. Label the container with contents, total volume, dilution percentage, and batch date.

```
batch([
  add(rum, 88oz),
  add(simple_syrup, 33oz),
  add(dilution_water, 38.5oz),
  add(lime_juice, 33oz)   ← citrus last, seal immediately
])
→ batch_v1: labeled, sealed, 192oz total
```

---

## Step 5: chill — Chill the batch, not just the glass

The batch must reach serving temperature before the event starts. Room-temperature batch poured over ice will dilute unpredictably as the ice races to chill the liquid. Chill the batch to near-freezing in advance so the ice at service is doing maintenance, not work.

```
chill(batch_v1, target_temp: 34°F, method: refrigerate_overnight)
→ batch_chilled: { temp: 35°F, ready_for_service: true }
```

---

## Step 6: ice — Choose the right ice for the service format

Ice selection is a batch-critical decision, not an aesthetic one. Large format ice dilutes slowly — right for a self-serve format where guests pour themselves and linger. Crushed ice dilutes fast — only use it if service is rapid and volume is high.

```
ice(large_format_cube, 1.5_inch)
→ { dilution_rate: slow, melt_window: 20_30min, correct_for: cocktail_hour_service }
```

---

## Step 7: time — Account for service window timing

A batch served at the start of a 3-hour event will be depleted before the end if not staged. Calculate consumption rate and plan refills or a second batch. The batch that runs out at hour 2 is a service failure, not a compliment.

```
time(service_window: 3hrs, consumption_rate: est_1_drink_per_guest_per_hr)
→ {
    guests: 40,
    projected_drinks: 80-120,
    batch_covers: 44 servings,
    action: prepare_second_batch_or_backup_cocktail
  }
```

---

## Step 8: serve — Execute the pour consistently

Serving from a batch requires a consistent pour volume — a jigger or a measured spout, not a freehand pour. The batch is pre-balanced; a generous pour breaks the ratio for that glass. Train whoever is pouring before service starts.

```
serve(batch_chilled, pour: 4.5oz_per_glass, vessel: coupe, garnish: lime_wheel)
→ { consistency: high, speed: fast, quality: uniform_across_all_40_servings }
```

---

Batching is not a shortcut — it is a pre-commitment. Every decision that a bartender normally makes in 60 seconds per cocktail must be made once, correctly, before service begins. The math for dilution is non-negotiable: get it wrong and 40 guests receive the same wrong drink with no correction possible. The batch that works is the batch that was built like a single serving, then scaled with precision.
