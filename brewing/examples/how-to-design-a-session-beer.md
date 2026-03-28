# How to Design a Session Beer

> Solved with `pipe(gravity, malt, hops, yeast, ratio, balance, technique, flavor)`

A brewer sets a hard constraint — 3.5% ABV — and must design a beer that still has complexity, drinkability, and a reason to exist beyond its low alcohol content.

---

## Step 1: gravity — Work backward from the ABV target

ABV is a function of gravity drop: (OG − FG) × 131.25. To hit 3.5% ABV with a typical ale yeast attenuating 75%, you need an OG of 1.036 and a FG of 1.009. This is the entire design constraint. Everything else — the grain bill, the hops, the yeast — must fit within this narrow gravity window.

```
gravity(
  target_ABV: 3.5%,
  attenuation: 75%,
  solve_for:  [OG, FG],
  result:     { OG: 1.036, FG: 1.009 }
)
→ gravity_envelope
```

---

## Step 2: malt — Choose malts for flavor density, not fermentable weight

Low gravity does not mean low flavor. It means you cannot use fermentable sugar as your flavor vehicle — you have to use malt character directly. Shift toward crystal malts, Munich, and aromatic malts that contribute color, body, and flavor independent of fermentables. A pound of crystal 60L in a 5-gallon 1.036 beer punches harder than in a 1.065 IPA because there is nothing to hide behind.

```
malt(
  grain_bill: [
    pale_ale_malt(6lb,   purpose: base_fermentables),
    munich_malt(1lb,     purpose: bready_depth),
    crystal_60L(0.5lb,   purpose: caramel_body_color),
    flaked_oats(0.5lb,   purpose: mouthfeel_fullness)
  ],
  expected_OG: 1.036,
  mash_temp:   156°F(higher_than_normal → less_attenuation → more_body)
)
→ malt_bill
```

---

## Step 3: hops — Use restraint as a design choice, not a limitation

At OG 1.036, a heavily-hopped beer tips out of balance immediately. The malt simply cannot support 45 IBUs. Target 20–25 IBUs with late hop additions weighted toward flavor and aroma rather than bitterness. This forces you to use hops expressively: one or two varieties that complement the malt rather than overwhelm it.

```
hops(
  target_IBU: 22,
  bittering:  nugget(0.4oz, at: 60_min),
  flavor:     hallertau(0.5oz, at: 15_min),
  aroma:      saaz(0.75oz, at: 0_min),
  style:       malt_forward_with_herbal_finish
)
→ hop_schedule
```

---

## Step 4: yeast — Select for ester and flavor contribution

At low gravity, yeast character is amplified — there is less substrate competing for your attention. A neutral American ale yeast (US-05) will produce a clean but thin beer. A British strain like Wyeast 1968 or WLP002 adds biscuit and light fruity esters that fill the flavor gap the reduced grain bill left behind. Match the yeast to the flavor profile you are building toward.

```
yeast(
  strain:      WLP002_English_Ale,
  attenuation: 63–70%(leaves_more_residual_sweetness),
  esters:      low_to_moderate_fruity,
  pitch_temp:  66°F,
  rationale:   "underfermenting_slightly_preserves_body_in_low_gravity_beer"
)
→ yeast_selection
```

---

## Step 5: ratio — Balance bitterness to gravity with precision

IBU:OG ratio is the fundamental balance equation. A 1.050 IPA at 50 IBUs has a ratio of 1.0 — balanced. At OG 1.036, 50 IBUs gives a ratio of 1.39 — aggressively bitter and undrinkable. Target a ratio of 0.55–0.65 for a malt-forward session beer: enough bitterness to keep it from being cloying, not so much that the malt has nothing to stand on.

```
ratio(
  IBU: 22,
  OG_points: 36,
  IBU_to_OG_ratio: 22/36 = 0.61,
  target_range: [0.55, 0.65],
  result: Ok("balanced — malt leads, bitterness supports")
)
→ balance_confirmed
```

---

## Step 6: balance — Tune mouthfeel to compensate for lower body

Session beers feel thin because lower alcohol means lower viscosity and less thermal sensation. Compensate with process: mash higher (156°F instead of 152°F) to leave more unfermentable dextrins. Add flaked oats for beta-glucan body. Carbonate slightly lower (2.2 volumes instead of 2.5) so the CO2 doesn't cut through what little mouthfeel exists.

```
balance(
  mouthfeel_targets: {
    mash_temp:    156°F(increases_dextrin_body),
    adjuncts:     flaked_oats(0.5lb),
    carbonation:  2.2_volumes_CO2
  },
  goal: "beer_that_feels_substantial_despite_low_ABV"
)
→ process_adjustments
```

---

## Step 7: technique — Use dry-hopping to add aroma without bitterness

Dry hopping adds zero IBUs and zero fermentables — it only adds aroma. In a session beer where you cannot load more malt or more bittering hops without destroying the balance, dry hopping is a free complexity multiplier. Two ounces of Hallertau Blanc at 68°F for 3 days adds white wine and floral notes that make the beer feel sophisticated, not diminished.

```
technique(
  method:      dry_hop,
  hops:        hallertau_blanc(2oz),
  temperature: 68°F,
  duration:    3_days,
  IBU_added:   0,
  effect:      floral_stone_fruit_aroma(perceived_complexity++)
)
→ aroma_layered_beer
```

---

## Step 8: flavor — Evaluate against intent, not against full-strength standards

The final test is not "does this taste like a full-strength beer?" It is "does this taste like a deliberate, complete beer?" Session beers are not lesser beers — they are beers with a different contract. Evaluate: Is the malt character evident? Is the hop aroma expressive? Is the finish clean? Does it make you want another sip? These are the right questions.

```
flavor(
  evaluation: [
    malt_character:   "biscuit_and_light_caramel_present",
    hop_aroma:        "floral_and_herbal_from_saaz_and_hallertau_blanc",
    bitterness:       "present_but_supportive",
    finish:           "clean_dry_with_residual_sweetness",
    drinkability:     "compels_another_sip"
  ]
)
→ Ok("session_beer_complete_on_its_own_terms")
```

---

Constraint is not the enemy of creativity — it is the engine of it. The full-strength brewer has room to compensate: more malt hides off-flavors, more hops mask thin body, more alcohol covers fermentation faults. The session brewer has no surplus. Every gram of grain, every half-ounce of hops, every degree of mash temperature is load-bearing. The result, when it works, is a beer that earns its complexity honestly — because it had no other choice.
