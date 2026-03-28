---
type: operator
symbol: blend
arity: 2
layer: 1
---

# blend — Brewing Algebra Operator

## Signature
```
blend(batch_A: finished_beer, batch_B: finished_beer, ratio: number) → blended_product
```

## What It Does

Combines two or more already-fermented, already-finished beers into a single product. Blending operates post-fermentation — neither input undergoes new fermentation as a result of the blend. The output is defined by the proportional contribution of each input and by the interaction effects between them (pH shift, carbonation equilibration, flavor synergy or conflict).

`blend` is distinct from `cross` (which combines fermentable substrates before fermentation, producing a new co-fermented product) and from `stack` (which repeats techniques within one batch). Blending requires two separate, complete products; the blend is a new product that did not exist before the combination.

**Key question before applying:** Are both inputs stable and finished? If either input is still actively fermenting, the blend will continue to evolve unpredictably — this is a `cross`, not a `blend`. Blending requires closed systems.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `batch_A` | First finished beer (gravity, pH, carbonation, character profile) |
| `batch_B` | Second finished beer |
| `ratio` | Proportional contribution of each (by volume) |
| `timing` | Pre-packaging, at-packaging, or at-service |

---

## Documented Blendings

### Gueuze — vintage lambic blending
`blend(young_lambic, old_lambic, ratio: 1-3 years)`:
- Young lambic (1 year): carbonation substrate, fresh lactic character, remaining fermentables for bottle conditioning
- Old lambic (2–3 years): complexity, oak character, developed Brett expression, dry finish
- Blend provides what neither single vintage can: the complexity of age + the carbonation potential of youth

This is the primary quality control mechanism in the lambic tradition. Poor batches are neutralized by blending; extraordinary batches are preserved as single-vintage gueuze or reserved for future blends.

### Solera barrel — rolling vintage blend
`blend(current_vintage, retained_solera_fraction, ratio: annual)`:
- Each year: draw 30–40% of the barrel; refill with fresh beer
- The retained fraction contains stacked vintages in equilibrium
- The drawn fraction is blended with other barrels before packaging

### Session beer — alcohol dilution blending
`blend(full_strength_base, water_or_low_gravity_beer, ratio)`:
- High-gravity base fermented to full attenuation
- Blended down to target ABV with water or a separately fermented low-gravity beer
- Common in commercial lager production; emerging in craft session production

### Style repair blending
`blend(over_bitter_batch, under_bitter_batch, ratio)`:
- Two out-of-spec batches, each unusable alone
- Blended to produce an in-spec combined product
- Standard practice in quality control; not a failure — a skill

### Parti-gyle blend
`blend(first_runnings_beer, second_runnings_beer, ratio)`:
- First runnings: high gravity, rich malt character
- Second runnings: low gravity, thinner body
- Blended back at ratio to produce a target-gravity beer between the two extremes

---

## Ratio Exploration

```
blend(young_lambic, old_lambic):
  100% young: flat, sharp, acidic, undeveloped
  75% young / 25% old: carbonation-dominant, some complexity
  50% / 50%: balanced, productive range begins
  25% young / 75% old: complexity dominant, carbonation at risk
  100% old: flat, complex, dry — needs young to condition

productive range for gueuze: 30–60% young by volume
```

The productive range is batch-specific. No formula predicts it in advance; bench blending (small-scale ratio trials before committing the full volume) is the standard practice.

---

## Limits

**Active fermentation contamination:** If batch_B is still fermenting (live Brett, active LAB), adding it to batch_A does not blend — it inoculates. The result is a `cross`, not a `blend`. Verify terminal gravity and stable pH before blending.

**pH shift effects on flavor:** Blending a pH 3.2 sour with a pH 4.5 pale ale produces a pH between them, but bitterness perception changes non-linearly with pH. The blended bitterness will be sharper than either input suggests. Calculate expected pH of the blend before proceeding.

**Carbonation interaction:** If one input is bottle-conditioned and the other is force-carbonated, the active yeast from the bottle-conditioned beer will over-carbonate the force-carbonated contribution. Bench blend in closed containers before packaging.

**Dilution floor:** Blending with water or a very low-gravity beer below ~30% original volume fraction begins to strip malt and hop character proportionally. The floor for flavor retention varies by style; document it experimentally.

---

## Composes With

- `fix` — run a `fix` series to understand each input beer's individual character before designing the blend
- `scale(ratio)` — systematically explore the ratio parameter through bench blending
- `partition` — partition one batch into two streams, treat differently, then blend back
- `stack` — stack can produce intermediate products that feed a later blend
