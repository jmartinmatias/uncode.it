---
id: unfold-001
date: 2026-03-29
brewer: house
layer: 2
operator: unfold
base_spec: ale/L5, belgian-golden-strong/L8
prior_log: null
status: hypothesis
---

# Temperature Trajectory — Belgian Golden Strong as a Three-Act Product

## Observation

Most beers are served at a single temperature. Belgian golden strong at 4°C tastes like a lager. At 14°C it reveals the yeast character it actually is. The gap between these two states is the product.

## Hypothesis

**Mechanism:** `restrict ∘ unfold(beer: duvel-std-001, timeline: [4°C@0min, 8°C@8min, 14°C@18min])` designs the encounter as a deliberate sequence of three distinct character states within a single pour. At 4°C (immediate pour), carbonation and cold suppress the esters; the beer reads as crisp and light. At 8°C (5–8 min), carbonation integrates and the ester signature (pear, peach) emerges. At 14°C (12–18 min), phenols develop, alcohol warms, and the structural complexity of the high-gravity malt and yeast base is fully present. The trajectory is the product — not any single temperature state.

**Expected delta:** A tasting experience with three distinct perceived products from one pour. Guests note the beer changing in the glass without being told why. The ester emergence at 8°C is the most salient perceptual event and serves as the experiential anchor.

**Failure mode:** The beer either (a) warms too fast and the cold act is too brief to register, or (b) the yeast character is too subtle to produce a perceptible difference between 8°C and 14°C. The failure mode is a flat trajectory — one beer at three temperatures rather than three distinctly perceived states.

---

## Parameters

### Base recipe
| Component | Value |
|---|---|
| Style / family | Belgian golden strong ale |
| OG target | 1.072 |
| FG target | 1.008 |
| IBU target | 30 |
| SRM target | 3 |
| ABV target | 8.5% |
| Batch size | 20 L |

### Changes from base (what the operator does)
| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Serve temperature | Single temp (6–8°C) | 4°C → 8°C → 14°C staged trajectory | Design the encounter, not the fixed state |
| Glass | Pint or goblet | Tulip, 180 mL pour (not filled) | Smaller pour ensures trajectory completes before beer is consumed |
| Serving format | Single pour | Three-stage card placed with glass | Physical artefact directs guest attention at each threshold |
| Tasting context | Bar or casual | Closed format, seated, 4–8 guests | Trajectory requires minimum 18 min; format must protect that time |

### Confound controls
The beer recipe is identical across all sessions. Only the encounter format (serve temperature, glass, card, social context) varies. A control session uses the same beer served at 6°C in a standard glass without instruction.

---

## Brew Day Plan

This log documents the encounter design, not a new recipe. The base beer (duvel-std-001) is used. The brew day plan for the base recipe is in that log.

**Encounter preparation:**
- [ ] Chill bottles to 4°C (minimum 4 hours)
- [ ] Pre-chill tulip glasses
- [ ] Print temperature-stage cards (one per guest)
- [ ] Designate food pairings: aged Gouda (4°C stage), candied ginger (8°C stage), buckwheat honey (14°C stage)
- [ ] Brief host (one sentence per stage; do not over-narrate)

---

## Operator Notes

The `unfold` operator reframes "when do I serve this beer" as a design variable rather than a practical question. The key design insight is that the timeline is specified in minutes, not months — short-term temperature trajectory is also a valid unfolding. Most literature on `unfold` focuses on bottle-aged beer over years; this application works at the scale of a single tasting session.

---

## Result

*To be filled in after first session.*

### Sensory evaluations

#### At 4°C (pour)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Ester character | | |
| Phenol character | | |
| Carbonation perception | | |
| Overall | | |

#### At 8°C (~8 min)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Ester character | | |
| Phenol character | | |
| Carbonation perception | | |
| Overall | | |

#### At 14°C (~18 min)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Ester character | | |
| Phenol character | | |
| Carbonation perception | | |
| Overall | | |

---

## Assessment

### Delta from base
*To be filled in after first session.*

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

---

## Next

If confirmed: formalize as a `stage ∘ unfold` composition — combine with `stage` operator to add a contextual narrative layer at each temperature threshold. Minimum next specification: `stage(unfold(beer: duvel-std-001, timeline: [4°C@0min, 8°C@8min, 14°C@18min]), cue: [physical-card, verbal-host-prompt])`. Target spec to promote: L2 encounter pattern for temperature-trajectory tastings applicable to any high-complexity ale.

If failure mode triggered (flat trajectory): test with a more extreme beer — Belgian tripel or barleywine — where the yeast character is stronger and the perceptual difference between cold and warm is more salient.
