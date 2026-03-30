---
id: duvel-novel-001
date: 2026-03-29
brewer: house
layer: 1
operator: transpose
base_spec: belgian-golden-strong/L8
prior_log: duvel-std-001
batch_id: BRW-2026-002
status: hypothesis
---

# Duvel-Style with Ginjo Cold-Fermentation Transposition — Sake Cold-Aromatic Technique Applied to Belgian Strong

## Observation

The standard Duvel recipe (`duvel-std-001`) relies on WY3787 fermented warm (18°C rising to 22°C) to develop
its ester signature: pear and apple esters from ethyl acetate and isoamyl acetate production at elevated
temperatures. This warm fermentation is canon for Belgian strong ales but is not the only possible path
to aromatic complexity at high ABV. Japanese ginjo-style sake production achieves extraordinary aromatic
intensity — ultra-clean melon, pear, and floral ginjo aroma — through fermentation at 8–12°C with slow,
stressed yeast metabolism. The technique produces a specific aroma profile (ethyl caproate, ethyl caprylate,
isoamyl acetate) that shares character with Belgian esters but at a fundamentally different intensity and
cleanliness. Transposing the ginjo cold-fermentation technique onto the Duvel base asks: what does a
Belgian golden strong become if the ester character is built at cold temperatures through a slow, ginjo-style
fermentation rather than the canonical warm Belgian approach?

## Hypothesis

**Mechanism:** `transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)`

Ginjo fermentation works via metabolic stress: at 8–12°C, S. cerevisiae diverts fermentation intermediates
toward ester-forming pathways at higher rates than at warm temperatures. Isoamyl acetate (banana/pear)
and ethyl esters (ethyl caproate: apple/wine; ethyl caprylate: pear/floral) are produced in greater
quantity at low temperature because the rate of acyl-CoA ester synthesis outpaces enzymatic hydrolysis
at cold conditions. The technique was developed in sake to produce the signature ginjo-ka aroma. Applied
to a Belgian strong wort (high-gravity, Pilsner malt + clear sugar, Saaz-bittered), the same metabolic
pathway should produce a cold-built ester profile with:

1. Higher ethyl ester concentration (ethyl caproate, ethyl caprylate) relative to warm fermentation —
   producing a cleaner, more wine/fruit-forward aroma with less of the traditional phenolic spice
2. Lower fusel alcohol production (higher-temperature fermentations produce more n-propanol, isobutanol,
   and isoamyl alcohol as metabolic byproducts; cold fermentation reduces fusel load)
3. Extended fermentation timeline (3–5 weeks at 8°C vs. 2 weeks at 18–22°C)
4. Cleaner palate with fruit ester dominance: expected to shift the profile from "Belgian spicy-fruity"
   toward "clean white wine and pear, high alcohol but no warmth"

The yeast strain must be capable of reliable attenuation at cold temperatures. WY3787 is not optimized
for cold fermentation; this transposition requires a concurrent `substitute(WY3787, WY3068 Weihenstephan
Weizen)` — WY3068 is a high-ester, cold-tolerant S. cerevisiae capable of clean fermentation at 10–12°C
and known for producing isoamyl acetate and ethyl esters at cold temperatures (it is the canonical
Hefeweizen strain but produces dramatically different character when cold-fermented). Alternatively,
a wine yeast (Premier Blanc / EC-1118) at 10°C would produce the most neutral, ultra-clean high-ester
profile (sake yeast analog), though at the cost of Belgian phenol complexity entirely.

This experiment uses WY3068 at 10–12°C as the primary hypothesis, with EC-1118 as a comparison vessel.

**Expected delta from `duvel-std-001`:**
- Phenolic/spicy character: significantly reduced or absent (WY3068 produces less 4-vinyl guaiacol at cold; EC-1118 none)
- Isoamyl acetate: elevated (banana/pear; more prominent at cold temperature in WY3068)
- Ethyl caproate / ethyl caprylate: elevated (wine-apple-pear; cold temperature shifts ester synthesis)
- Fusel alcohol: reduced (less isoamyl alcohol, less n-propanol)
- Fermentation time: extended 5 weeks at 10°C vs. 2 weeks standard
- Finish: expected drier and colder-seeming, more "wine" in character, less "spice"
- Overall character: Belgian golden strong meets ginjo sake — pale, crystalline, intensely fruity without phenol

**Failure mode:** Insufficient attenuation at cold temperature (FG above 1.015) due to yeast activity
slowdown; or conversely ester overwhelm — banana-forward imbalance from WY3068 at high ABV context
drowning the delicate Saaz-and-candi-sugar structure. If the result simply tastes like a defective
Hefeweizen rather than a novel Belgian-ginjo hybrid, the transposition has failed to carry the source
technique's specific mechanism.

---

## Parameters

### Base recipe (identical to `duvel-std-001` except yeast and fermentation temperature)
| Component | Value |
|---|---|
| Style / family | Belgian golden strong — ginjo cold-fermentation variant |
| OG target | 1.073 |
| FG target | 1.008–1.010 |
| IBU target | 30 |
| SRM target | 3 |
| ABV target | 8.3–8.5% |
| Batch size | 20 L (split into 2 × 10 L vessels for yeast comparison) |

### Grain bill and hop schedule
Identical to `duvel-std-001`. No changes to malt, candi sugar, hops, or water profile.

| Ingredient | Quantity (kg) | Notes |
|---|---|---|
| Weyermann Pilsner malt | 4.60 kg | Same as standard |
| Belgian clear candi sugar | 0.51 kg | Same as standard |
| Styrian Goldings (60 min) | 28 g | Same as standard |
| Saaz (15 min) | 20 g | Same as standard |
| Saaz (flameout) | 10 g | Same as standard |

### Changes from base (what the operator does)

Base values drawn from `belgian-golden-strong/L8` spec and `duvel-std-001`.

| Component | Base value (L8 spec / `duvel-std-001`) | Experimental value | Reason |
|---|---|---|---|
| Yeast strain (Vessel A) | WY3787 Trappist High Gravity (L8 spec: WY3787 or WY1388) | WY3068 Weihenstephan Weizen | Cold-tolerant; ester-producing at 10°C |
| Yeast strain (Vessel B) | WY3787 Trappist High Gravity (L8 spec: WY3787 or WY1388) | EC-1118 Premier Blanc (wine yeast) | Maximum ester-clean profile; sake yeast analog |
| Pitch temperature | 18°C (L8 spec: 17–19°C) | 10°C (both vessels) | Ginjo cold fermentation protocol |
| Primary fermentation temp | 18°C rising to 22–24°C (L8 spec: pitch 17–19°C, peak 22–24°C) | 10°C constant (both vessels) | Ginjo technique: no temperature ramp |
| Fermentation ramp | 18→22°C over 7 days (L8 spec: rise to 22–24°C during active fermentation) | None — hold constant at 10°C | Ginjo technique eliminates ramp |
| Diacetyl rest | 24°C for 2 days | Raise to 16°C for 3 days before crash | Cold rest equivalent at reduced temp |
| Cold conditioning | 3–6 weeks at 0–2°C (L8 spec range); 17 days in standard | 17 days at 2°C (same) | Held constant; not the variable under test |
| Fermentation duration | 12–14 days primary (standard protocol) | 28–35 days primary | Cold fermentation is slower |
| Pitch rate | 0.75 MM/mL/°P (L8 spec implied standard pitch) | 1.25 MM/mL/°P (both vessels) | Compensate for cold yeast metabolism |

### Confound controls
- Wort split post-boil from single 20 L batch; identical wort composition between vessels
- Same water profile, same hop lots, same grain crush
- Only yeast strain and fermentation temperature profile differ from standard
- Vessel A (WY3068) and Vessel B (EC-1118) held at same 10°C throughout primary
- Identical packaging protocol: force carbonate to 4.0 vol CO₂ (avoid bottle conditioning ambiguity)

---

## Brew Day Plan

*(Cold-fermentation protocol — key departures from `duvel-std-001` are marked [COLD].)*

### Equipment prep (2 days before)
- [ ] Prepare WY3068 starter: 2 L on stir plate at 12°C for 48 h [COLD — slower propagation; start earlier than for warm strains]
- [ ] Prepare EC-1118: rehydrate 5 g dry yeast in 50 mL water at 25°C on brew day; do not overheat
- [ ] Pre-cool fermentation chamber to 10°C; confirm temperature holds stable before brew day
- [ ] Sanitize two 10 L fermenters, airlocks, transfer siphon; label Vessel A (WY3068) and Vessel B (EC-1118)
- [ ] Weigh and mill grain: 4.60 kg Weyermann Pilsner malt
- [ ] Prepare hop additions in labeled bags: 28 g Styrian Goldings, 20 g Saaz (15 min), 10 g Saaz (flameout)
- [ ] Weigh clear candi sugar: 510 g

### Mash and boil (identical to duvel-std-001)
- [ ] Heat 15 L strike water to 68°C; mash in; verify 63°C ± 0.5°C
- [ ] Check and record mash pH (target 5.30–5.40)
- [ ] Rest 75 min at 63°C; iodine test at 60 min
- [ ] Mash-out at 76°C for 10 min; vorlauf 2–3 L; collect first runnings
- [ ] Batch sparge: 10 L at 76°C; collect ~24 L pre-boil volume
- [ ] Measure pre-boil gravity (target 1.057)
- [ ] 60 min: add 28 g Styrian Goldings
- [ ] 15 min: add 20 g Saaz
- [ ] 10 min: add 510 g clear candi sugar; stir to dissolve
- [ ] 5 min: add Irish moss / Whirlfloc
- [ ] Flameout: add 10 g Saaz; whirlpool 5 min; rest 10 min
- [ ] Measure OG (target 1.073)

### Chill and split [COLD]
- [ ] Chill wort to 10°C — must go 8°C lower than the standard recipe; allow more chiller time [COLD]
- [ ] Confirm wort temperature at 10°C before transfer; warmer pitch will shift ester profile toward standard
- [ ] Split equally into Vessel A and Vessel B (~10 L each)
- [ ] Aerate both vessels vigorously (shake 2 min each or pure O₂ 45 sec each)

### Pitch [COLD]
- [ ] Vessel A: decant WY3068 starter; pitch settled yeast cake; swirl to mix
- [ ] Vessel B: pitch rehydrated EC-1118; swirl to mix
- [ ] Move both vessels to fermentation chamber at 10°C
- [ ] Fit airlocks; label with date, vessel ID, strain, OG

### Cold fermentation monitoring [COLD — expect longer timeline]
- [ ] Day 2–3: check for airlock activity; lag is longer at 10°C — no action before day 3 [COLD]
- [ ] Day 7: take gravity samples from both vessels; expect 1.045–1.055 (slow start is normal)
- [ ] Day 14: gravity check; EC-1118 (Vessel B) may be ahead; if WY3068 > 1.040, raise to 12°C
- [ ] Day 21: gravity check; target < 1.020 by this point for both vessels
- [ ] Day 28: check for terminal gravity; if stable across 2 consecutive readings 3 days apart, proceed
- [ ] Day 28–32: raise both vessels to 16°C for 3-day warm rest (diacetyl cleanup equivalent) [COLD variant]
- [ ] Day 32: aroma check — note ethyl esters (apple/wine/pear) vs. isoamyl acetate (banana) in each vessel
- [ ] Day 35: cold crash both vessels to 2°C; hold 4 days minimum for yeast compaction and clarity
- [ ] Day 39–52: cold condition at 2°C; package when clear

### Packaging (force carbonate — no bottle conditioning)
- [ ] Confirm FG (target 1.008–1.010 each vessel); record actual
- [ ] Transfer to sanitized kegs under CO₂ pressure; minimize O₂ exposure
- [ ] Force carbonate to 4.0 vol CO₂ at 0°C: approximately 26 psi for 48 h, then reduce to serving pressure
- [ ] Pull first pint; check clarity and aroma before sensory evaluation

---

## Brew Record

### Brew day: 2026-03-29

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 63°C | |
| Mash duration | 75 min | |
| Mash pH | 5.35 | |
| Pre-boil volume | 24 L | |
| Pre-boil gravity | 1.057 | |
| Boil duration | 75 min | |
| Post-boil volume | 22 L | |
| OG | 1.073 | |
| Pitch temperature | 10°C (chill further than standard) | |
| DO at pitch (ppb) | <100 | |
| Yeast lot | WY3068 (Vessel A); EC-1118 (Vessel B) | |

### Fermentation

| Date | Gravity (A) | Gravity (B) | Temperature | Notes |
|---|---|---|---|---|
| Day 0 | 1.073 | 1.073 | 10°C | Pitch day; expect 36–48 h lag |
| Day 7 | | | 10°C | |
| Day 14 | | | 10°C | |
| Day 21 | | | 10°C | |
| Day 28 | | | 10°C | Check terminal |
| Day 32 | | | 16°C | Warm rest before crash |
| Day 35 | | | 2°C | Cold crash |
| Day 52 | | | 2°C | Cold conditioning complete; package |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | 1.008–1.010 | |
| Package date | Day 52 | |
| CO₂ volumes | 4.0 (force carbonate) | |
| DO at fill (ppb) | <50 | |
| Volume packaged (each vessel) | 9–9.5 L | |

---

## Operator Notes

*Record inline observations. Key things to watch:*
- *Fermentation onset: expect 36–48 h lag at 10°C vs. 12–18 h at 18°C for standard*
- *Gravity at day 14: if above 1.040, attenuation is at risk — consider raising to 12°C*
- *Aroma at sampling: note character vs. standard — look specifically for ethyl caproate (apple/wine) vs. 4-vinyl guaiacol (clove/spice)*
- *EC-1118 vessel: expect faster, cleaner fermentation with minimal sensory character beyond ester and alcohol*

---

## Result

### Measurements

| Parameter | Vessel A (WY3068) | Vessel B (EC-1118) | Standard (duvel-std-001) |
|---|---|---|---|
| OG (measured) | | | 1.073 |
| FG (measured) | | | 1.008 |
| ABV (calculated) | | | 8.5% |
| IBU | 30 (calculated) | 30 (calculated) | 30 |
| SRM | ~3 | ~3 | 3 |
| pH (finished beer) | | | |

### Sensory evaluations

#### At packaging (day 0)
| Dimension | Score A (1–5) | Notes A | Score B (1–5) | Notes B |
|---|---|---|---|---|
| Aroma intensity | | | | |
| Aroma character | | Expect: pear/banana (isoamyl acetate), apple/wine (ethyl esters) | | Expect: clean white wine, light pear, no phenol |
| Flavor accuracy | | | | |
| Bitterness | | | | |
| Body / mouthfeel | | | | |
| Finish | | | | |
| Overall | | | | |

#### At 4 weeks
| Dimension | Score A | Notes A | Score B | Notes B |
|---|---|---|---|---|
| Aroma intensity | | | | |
| Aroma character | | Compare to standard: less spice, more fruit? | | |
| Flavor accuracy | | | | |
| Bitterness | | | | |
| Body / mouthfeel | | | | |
| Finish | | | | |
| Overall | | | | |

---

## Assessment

### Delta from base
*To be completed after tasting. Key questions:*
- *Does cold fermentation produce measurably higher ethyl ester concentration?*
- *Is phenolic character absent in both vessels compared to WY3787 warm standard?*
- *Which vessel profile — WY3068 or EC-1118 — better fulfills the ginjo-Belgian concept?*
- *Is attenuation sufficient at cold temperature, or does the ferment stall?*

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

### Outcome label
- [ ] Dead end — ester overwhelm (banana-dominant) or attenuation failure
- [ ] Variant — minor ester shift; interesting but not distinct enough for a new spec
- [ ] Significant — clear ester profile shift; wine-forward Belgian strong is a genuine new character
- [ ] Candidate — neither vessel tastes like any existing Belgian strong style; opens new spec

---

## Next

**Primary path (if Vessel A — WY3068 — produces cleaner ester profile with reduced phenol):**

**Operator:** `fix`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Fermentation temperature — WY3068 at 10°C confirmed as reliable cold-fermentation protocol
**Why:** Before scaling the ginjo technique, a confirmation batch with WY3068 only (no comparison vessel) must demonstrate reproducible attenuation (FG ≤ 1.010) and the expected ester shift; single variable, single batch, clean confirmation signal.

**Secondary path (if Vessel A confirmed — optimize temperature):**

**Operator:** `scale`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Primary fermentation temperature — 8°C → 14°C sweep (three batches: 8°C, 10°C, 12°C)
**Why:** Find the cold temperature that maximizes ethyl ester concentration without triggering attenuation stall; 10°C is the hypothesis but the optimal may be 12°C (better attenuation) or 8°C (more ginjo ester intensity).

**Alternative path (if Vessel B — EC-1118 — produces wine-clean profile):**

**Operator:** `substitute`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Yeast — EC-1118 replaces WY3787 as the production strain for a sake-method variant
**Why:** EC-1118 with confirmed attenuation at cold temperature opens a formally distinct sub-style: Belgian golden strong brewed with wine yeast; if sensory evaluation confirms the "sake-Belgian" character is novel and appealing, this path leads to a new spec derivation from L8.

**Dead end path (if both vessels fail — attenuation stall or ester overwhelm):**

**Operator:** `substitute`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Yeast — replace WY3068 with Lalvin Sake 9 (AWRİ 796) or Frootzen (Lallemand) as a cold-tolerant ale-ester yeast
**Why:** The ginjo mechanism may be sake-yeast specific; a genuine sake yeast at cold temperature is the next hypothesis; WY3068 may produce ester character that reads as Hefeweizen-in-wrong-context rather than the desired clean ginjo signature.

*If dead end is confirmed:* Note for future experimenters — the barrier is not temperature but yeast strain specificity; cold fermentation alone does not produce ginjo character without a yeast whose metabolic profile is optimized for that ester pathway.
