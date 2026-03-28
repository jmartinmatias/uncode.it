---
id: fix-001
date: 2024-05-08
brewer: house
layer: 1
operator: fix
base_spec: ale/L5, lager/L5, yeast/L0, fermentation-profile/L2
prior_log: null
status: closed
---

# Fix series — yeast strain comparison on shared pale ale base (4 strains)

## Observation

The brewery uses US-05 as its house ale yeast. Multiple recipes depend on its clean, neutral character.
We have no documented comparison of US-05 against alternative strains on our system, our water profile,
and our standard base recipe. When a recipe calls for "more ester character" or "more attenuation," we
are guessing which strain to reach for. This series eliminates the guessing.

## Hypothesis

**Mechanism:** Yeast strain is the dominant source of ester, phenol, attenuation, and flocculation variation
in ale fermentation on a neutral base recipe (no specialty hops, simple malt bill). Holding all other
variables fixed and varying only the yeast strain will reveal the strain-specific character of each
candidate in a directly comparable context.

**Expected delta:** Four distinct fermentation profiles (different attenuation curves, different ester
levels, different flocculation rates). Expected order of attenuation (high→low): Champagne/US-05 ≈ WY1318
> WY1272 > WY1968. Expected ester (high→low): WY1318 > WY1272 > US-05 > WY1968.

**Failure mode:** Insufficient differentiation between strains — all four produce essentially the same
fermentation and sensory result (would indicate the base recipe is too strong a signal; strain character
is masked).

---

## Parameters

### Base recipe (fixed across all four vessels)
| Component | Value |
|---|---|
| Style / family | American pale ale base (neutral; designed to minimize confounds) |
| OG target | 1.052 |
| FG target | Strain-dependent; record actual |
| IBU target | 30 (calculated; East Kent Goldings 60 min; no aroma hops — hop character held neutral) |
| SRM target | 4 (Pilsner malt 90%, Vienna malt 10%; no specialty) |
| ABV target | Strain-dependent |
| Batch size | 4 × 10 L (partitioned from one 44 L brew) |

### Strains (only variable)
| Vessel | Strain | Source | Attenuation spec | Character notes |
|---|---|---|---|---|
| A (control) | Safale US-05 | Fermentis, dry | 81% | Clean, neutral |
| B | Wyeast 1318 London Ale III | Wyeast, smack-pack | 73% | Stone fruit, low flocculation |
| C | Wyeast 1272 American Ale II | Wyeast, smack-pack | 73% | Nutty, slightly tart, medium-high attenuation |
| D | Wyeast 1968 London ESB | Wyeast, smack-pack | 67% | Stone fruit, caramel, high flocculation |

### Confound controls
- All four vessels share one brew: same mash, same wort, same sparge, same boil, same hop lot
- Partitioned post-boil at chilling; each vessel receives identical wort volume and gravity
- All pitched at 19°C ± 0.2°C
- DO at pitch: each vessel sampled; target <50 ppb
- Fermentation temperature held at 19°C for all vessels throughout primary (no diacetyl rest variation)
- No dry-hop additions
- Identical packaging protocol (same priming rate, same fill day)

---

## Brew Record

### Brew day: 2024-05-08

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 67°C | 67.1°C |
| Mash duration | 60 min | 60 min |
| Mash pH | 5.35 | 5.32 |
| Pre-boil volume | 52 L | 51.5 L |
| Pre-boil gravity | 1.042 | 1.043 |
| Boil duration | 60 min | 60 min |
| Post-boil volume | 45 L | 44.8 L |
| OG | 1.052 | 1.051 |
| Pitch temperature | 19°C | 18.9–19.3°C (range across 4 vessels) |
| DO at pitch (ppb) | <50 | A: 41, B: 38, C: 44, D: 36 |
| Wort split | 4 × 10 L | A: 10.1 L, B: 10.2 L, C: 10.2 L, D: 10.1 L |

### Fermentation

| Date | Vessel A (US-05) | Vessel B (WY1318) | Vessel C (WY1272) | Vessel D (WY1968) | Notes |
|---|---|---|---|---|---|
| 2024-05-08 | 1.051 | 1.051 | 1.051 | 1.051 | Pitch day |
| 2024-05-09 | 1.040 | 1.047 | 1.044 | 1.046 | A fermenting fastest |
| 2024-05-10 | 1.025 | 1.033 | 1.029 | 1.036 | |
| 2024-05-11 | 1.014 | 1.024 | 1.019 | 1.028 | |
| 2024-05-12 | 1.010 | 1.018 | 1.015 | 1.024 | A near terminal |
| 2024-05-13 | 1.009 | 1.015 | 1.012 | 1.020 | |
| 2024-05-14 | 1.009 | 1.013 | 1.010 | 1.017 | |
| 2024-05-15 | 1.009 | 1.012 | 1.009 | 1.015 | |
| 2024-05-17 | 1.009 | 1.011 | 1.009 | 1.014 | D still attenuating slowly |
| 2024-05-20 | 1.009 | 1.011 | 1.009 | 1.013 | All near terminal; cold crash 2°C |
| 2024-05-23 | 1.009 | 1.011 | 1.009 | 1.013 | Terminal confirmed |

### Packaging: 2024-05-24 (16 days post-pitch)

| Parameter | A (US-05) | B (WY1318) | C (WY1272) | D (WY1968) |
|---|---|---|---|---|
| FG (measured) | 1.009 | 1.011 | 1.009 | 1.013 |
| Apparent attenuation | 82% | 78% | 82% | 75% |
| ABV (calculated) | 5.5% | 5.2% | 5.5% | 5.0% |
| CO₂ volumes target | 2.3 | 2.3 | 2.3 | 2.3 |
| DO at fill (ppb) | 28 | 31 | 25 | 33 |

---

## Operator Notes

2024-05-09: WY1318 notably slower fermentation onset — 18 h lag vs. 8 h for US-05. Smack-pack was fully
swollen; not an underpitch issue. WY1318 consistently slower at 19°C per manufacturer specs.

2024-05-12: Vessel D (WY1968) has visible yeast clumping on vessel wall — high flocculation as expected.
Yeast dropping out faster than others; will need check at packaging that terminal is genuine.

2024-05-14: Smell comparison at same point of fermentation: A (US-05) — neutral, clean grain; B (WY1318) —
pronounced stone fruit (apricot, slight peach); C (WY1272) — light fruit, slightly tart edge; D (WY1968)
— fruit and caramel note already visible, slight fudge (monitor for diacetyl).

2024-05-17: D (WY1968): slight diacetyl detected on bench sample. Raised to 20°C for 48 h diacetyl rest;
returned to 19°C. Others: none detected.

---

## Result

### Measurements

| Parameter | A (US-05) | B (WY1318) | C (WY1272) | D (WY1968) |
|---|---|---|---|---|
| FG | 1.009 | 1.011 | 1.009 | 1.013 |
| Attenuation | 82% | 78% | 82% | 75% |
| ABV | 5.5% | 5.2% | 5.5% | 5.0% |
| pH | 4.35 | 4.28 | 4.31 | 4.40 |
| Time to terminal | 12 days | 15 days | 12 days | 15 days + diacetyl rest |

### Sensory evaluations — at 2 weeks (primary assessment point)

| Dimension | A (US-05) | B (WY1318) | C (WY1272) | D (WY1968) |
|---|---|---|---|---|
| Aroma: ester intensity | 1.2 | 4.1 | 2.3 | 3.4 |
| Aroma: ester character | Clean grain | Apricot / peach | Light apple, slight berry | Plum / slight caramel |
| Aroma: phenol | None | None | None | None |
| Clarity at 2 weeks | Slightly hazy | Very hazy | Clear | Clear (flocculated out) |
| Body | Medium | Medium-full | Medium-light | Medium-full |
| Attenuation perception | Dry | Medium-dry | Dry | Medium-sweet |
| Overall character | Clean, neutral | Fruit-forward, soft | Crisp, slightly tart | Stone fruit, round |

### Sensory at 4 weeks

| Dimension | A (US-05) | B (WY1318) | C (WY1272) | D (WY1968) |
|---|---|---|---|---|
| Ester intensity | 1.1 | 3.8 | 2.1 | 3.2 |
| Clarity | Clear | Hazy (still) | Clear | Clear |
| Overall character | Unchanged | WY1318 character stable | C slightly more tart at 4 wk | D round, integrated |

---

## Assessment

### Delta from base (strain-to-strain comparison)

| | vs. A (US-05 control) |
|---|---|
| WY1318 | +3 ester intensity; 4% lower attenuation; significantly slower (3 extra days); very hazy at packaging — low flocculation confirmed |
| WY1272 | +1 ester; same attenuation and timeline as US-05; slightly more tart; clearer than WY1318 |
| WY1968 | +2.2 ester; 7% lower attenuation; diacetyl risk confirmed (required rest); fastest flocculation; rounder body |

### Hypothesis evaluation
- [x] Mechanism confirmed — strain is clearly the dominant source of ester and attenuation variation
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

The failure mode (insufficient differentiation) was not triggered. All four strains produced clearly
distinguishable results on an identical base. WY1318 differentiation was particularly large.

### Outcome label
- [ ] Dead end
- [ ] Variant
- [ ] Significant
- [x] **Candidate** — knowledge asset, not a product; these findings define the brewery's yeast selection
  matrix; they feed every future recipe that involves a substitution or attenuation decision

**Note:** This `fix` series does not produce a new beer spec. It produces a documented yeast character
matrix that improves the quality of every future `substitute`, `cross`, or recipe design decision
involving these four strains.

---

## Findings Summary (for operational reference)

```
US-05 (control):
  → Most attenuative (82%); fastest; cleanest; neutral ester; use when yeast character should disappear
  → Baseline for all future strain comparisons on this system

WY1318 London Ale III:
  → 78% attenuation; 3 extra days; very low flocculation (plan extra cold conditioning or gelatin)
  → Strong apricot/peach ester; stable at 4 weeks; use for New England and English-style ales
  → Haze contribution is yeast-origin: useful for NEIPA; problem for clear ales

WY1272 American Ale II:
  → 82% attenuation (same as US-05); same timeline; medium-low flocculation
  → Light apple/berry ester; slight tartness; crisper perception than US-05
  → Use when a slight ester accent is wanted without the full WY1318 fruit profile

WY1968 London ESB:
  → 75% attenuation (lowest); requires diacetyl rest (add 48 h at 20°C before crash)
  → Plum/caramel ester; round body; high flocculation (clears fast)
  → Use for British styles; ESB, bitter, mild; the diacetyl risk is predictable and manageable
  → Do NOT use in recipes requiring high attenuation (above 80%)
```

## Next

This series is closed as a learning record. The findings feed the following decisions:

- Update `yeast-management/L4` spec to reference this comparison data
- Use WY1318 as candidate for a `substitute(US-05, WY1318)` experiment on the house NEIPA
  (hypothesis: WY1318's low flocculation compounds NEIPA haze; its stone-fruit ester complements
  Citra/Galaxy; its lower attenuation adds body at the same OG)
- Use WY1968 as candidate for a British bitter recipe (`substitute(US-05, WY1968)` on a lower-IBU,
  lower-gravity base to explore ESB-direction)
- Repeat this series with kveik strains (Voss, Lutra, Hornindal) on the same base for equivalent
  high-temperature strain characterization
