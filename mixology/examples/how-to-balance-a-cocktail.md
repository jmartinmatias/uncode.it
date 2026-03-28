# How to Balance a Cocktail

> Solved with `pipe(spirit, taste, bitter, sour, sweet, dilution, ratio, adjust, taste)`

A new cocktail recipe tastes boozy and flat — the spirit is dominating everything and the drink has no lift or dimension.

---

## Step 1: spirit — Identify what you're working with

Before adjusting anything, isolate the problem. Taste the spirit neat. Understand its proof, its dominant flavor character, its weight. You cannot balance what you haven't identified.

```
spirit(bourbon_107_proof)
→ { proof: 107, character: [caramel, oak, spice], weight: heavy, finish: long_hot }
```

---

## Step 2: taste — Diagnose the imbalance

Taste the cocktail as-built. Don't guess — taste. Map what you experience against the five channels: boozy, sweet, sour, bitter, savory. Identify what is missing and what is overwhelming.

```
taste(cocktail_as_built)
→ { boozy: high, sweet: low, sour: absent, bitter: absent, body: thin }
```

---

## Step 3: sour — Introduce acid to cut the heat

Alcohol heat reads as aggression. Acid is the fastest corrective: citrus introduces brightness and creates contrast that makes proof recede. A quarter ounce of lemon or lime juice changes the perception of the entire drink.

```
sour(lemon_juice, 0.25oz)
→ cuts perceived proof, lifts brightness, creates contrast against caramel
```

---

## Step 4: sweet — Add body and bridge

The flatness was partly about sweetness deficiency — sugar carries flavor and adds viscosity. A rich simple syrup (2:1) does double work: it sweetens and adds texture. The ratio to acid matters; they must pull against each other.

```
sweet(rich_simple_2to1, 0.5oz)
→ { sweetness: medium, body: improved, bridges: [bourbon_caramel, lemon_brightness] }
```

---

## Step 5: bitter — Use bitters as a signal layer

Two dashes of aromatic bitters do something the other channels cannot: they reveal the spirit's complexity and pull the components into a unified whole. Bitter is not a flavor to taste — it is a frequency that makes other flavors audible.

```
bitter(angostura, 2_dashes)
→ { function: tap, effect: [amplifies_spice, integrates_sweetness, defines_finish] }
```

---

## Step 6: dilution — Account for water

Dilution is not an afterthought. Shaking adds 20-25% water by volume; stirring adds 15-20%. At 107 proof, this drink needs dilution to open up — but the dilution must be controlled, not accidental.

```
dilution(shake_12_seconds)
→ adds ~0.75oz water, drops proof to ~68, opens aromatics, softens finish
```

---

## Step 7: ratio — Lock the corrected formula

Once the balance is right by taste, convert the adjustments into a fixed ratio. The ratio is the invariant — the contract between the recipe and every future instance of the drink.

```
ratio(spirit:sour:sweet:bitters, 2oz : 0.25oz : 0.5oz : 2_dashes)
→ ratio locked as { 8 : 1 : 2 : modifier }
```

---

## Step 8: adjust — Final micro-correction and confirm

Taste again with the ratio locked. Micro-adjustments happen here — not restructuring, just trimming. A few drops of saline to brighten. A half-dash more bitters. Nothing that breaks the ratio; everything that perfects it.

```
adjust(saline_solution, 6_drops)
→ final_cocktail: balanced, proof_integrated, finish_clean
```

---

## Step 9: taste — Confirm

Taste the finished drink. The test is not "does this taste good to me" — it is "does the spirit lead, does the acid lift, does the sweetness support, does the bitter resolve." If yes, the drink is balanced.

```
taste(final_cocktail)
→ { boozy: integrated, sweet: supporting, sour: bright, bitter: resolved, verdict: balanced }
```

---

Balance is not equality — it is hierarchy with no weak point. A 107-proof bourbon should still taste like a 107-proof bourbon in the finished drink. The job of acid, sweetness, and bitters is not to hide the spirit but to give it somewhere to land. When the balance is right, the proof disappears and the flavor remains.
