---
type: operator
symbol: add
arity: 2
layer: 1
---

# add — Brewing Algebra Operator

## Signature
```
add(element: ingredient | process_step, stage: process_position) → augmented_recipe
```

## What It Does

Introduces a new element into a recipe that did not previously contain it, without removing anything. The recipe grows. `add` is augmentation — the base recipe is unchanged in all its existing elements; the addition creates a new variant by extension rather than by replacement.

`add` is distinct from `substitute` (which replaces one element with another, keeping the recipe the same size) and from `cross` (which introduces a co-primary fermentable that defines the result as a hybrid). In `add`, the added element is an enhancement or secondary layer — it augments the base recipe's character without claiming co-primary status.

**Key question before applying:** Is this element additive (it adds a new layer of character without displacing anything) or substitutive (it performs the same structural role as something already in the recipe)? If the element replaces something — even implicitly — `substitute` is the correct operator. `add` is only appropriate when the base recipe is genuinely unmodified.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `element` | The ingredient or process step being added |
| `stage` | When in the process the addition occurs |
| `rate` | Quantity or intensity of the addition |
| `function` | What role the element plays in the augmented recipe |

---

## Documented Additions

### Secondary flavor additions

| Element added | Stage | Function | Canonical result |
|---|---|---|---|
| Lactose (milk sugar) | Kettle (15 min before flameout) | Non-fermentable sweetness, body | Milk stout; pastry stout |
| Coffee (cold-brew concentrate) | Post-fermentation, bright beer | Bitterness, roast, aroma | Coffee stout; coffee porter |
| Vanilla beans (split, soaked in vodka) | Secondary conditioning | Sweetness, vanillin aroma | Vanilla imperial stout |
| Cacao nibs | Secondary conditioning | Chocolate character, fat extraction | Chocolate stout |
| Cayenne / chili | Conditioning or kettle | Heat, capsaicin character | Chili beer |
| Fruit purée | Post-fermentation | Fruit character, fermentable sugar | Fruited sour; fruited stout |
| Coconut (toasted, secondary) | Conditioning | Coconut oil, tropical aroma | Pastry stout |
| Oak spirals / cubes | Secondary conditioning | Vanilla, tannin, barrel note without barrel | Pseudo-barrel character |

### Process step additions

| Process added | Stage | Function | Canonical result |
|---|---|---|---|
| Dry-hopping (to a recipe without it) | Post-fermentation | Volatile hop aroma, no added bitterness | Pale ale → dry-hopped pale ale |
| Whirlpool hop stand (to a kettle-hopped recipe) | Post-boil, pre-chill | Aroma hop oils without full isomerization | Additional aroma layer |
| Krausening (to a fully fermented beer) | Packaging | Natural carbonation via fresh active wort | Live carbonation; slight fresh character |
| Cold conditioning (to a recipe with only primary) | Post-primary | Clarity, yeast removal, smoothness | Conditioning step addition |
| Biotransformation temperature hold | Mid-fermentation | Thiol precursor conversion by yeast enzymes | Tropical thiol character on NEIPA |

### Organism additions (without replacing primary)

| Organism added | Stage | Function | Canonical result |
|---|---|---|---|
| Brett bruxellensis | Post-primary conditioning | Funky ester development (4-EP/4-EG), attenuation of dextrins | Wild ale character on a clean base |
| Lactobacillus (to a clean beer) | Post-primary conditioning | Lactic acid development | Intentional sourness added to existing beer |
| Champagne yeast | Post-conditioning | High-attenuation re-fermentation, added carbonation | Drier, more sparkling result |

---

## The Addition Rate Problem

Most additions have a productive range bounded by:
- **Below threshold:** the element is present but imperceptible
- **Productive range:** the element adds a distinct character layer without dominating
- **Above threshold:** the element dominates and displaces the base beer character

```
add(lactose):
  <20 g/L: body contribution; minimal sweetness perception
  20–40 g/L: perceptible sweetness; body enhancement (milk stout range)
  >60 g/L: cloying sweetness; base malt character obscured

add(vanilla):
  <0.5 vanilla beans/L: below threshold; no perceptible character
  0.5–1.5 beans/L: background vanilla note; integration with malt
  >3 beans/L: vanilla dominates; extract-character risk
```

Document the productive range for each addition in the derivation log.

---

## Add vs. Substitute

```
add(lactose, kettle) → sweetness and body added; no element removed; recipe is: [base_recipe + lactose]
substitute(glucose, lactose) → glucose is replaced; recipe size is the same; function is the same

add(dry_hop, cold_side) → aroma layer added to a kettle-only hopped beer; recipe grows
substitute(dry_hop, whirlpool_hop) → whirlpool hops replaced by dry-hop; same addition count
```

If the addition displaces something, it is a substitution. If the recipe grows, it is an addition.

---

## Limits

**Complexity ceiling:** Successive `add` operations increase recipe complexity. Each new element adds potential for interaction, off-flavor introduction, and quality control surface. A recipe with 15 secondary additions is harder to diagnose when something goes wrong. Apply `add` deliberately, not accumulatively.

**Secondary addition sanitation risk:** Post-fermentation additions (vanilla beans, cacao nibs, fruit purée) introduce microbiological risk. Each addition is a potential inoculation point. Sanitation protocols for secondary additions are different from and often more critical than primary addition protocols.

**Interaction with primary character:** Some additions interact with existing recipe elements in ways that are hard to predict. Lactose + roasted barley produces a specific mouthfeel interaction. Coffee + hop bitterness can produce a harsh compound bitterness. Run `partition` trials before adding to full batches.

---

## Composes With

- `scale` — after determining the addition works, `scale(rate)` to find the optimal quantity
- `sequence` — `add` specifies what; `sequence` specifies when; the combination is the complete addition specification
- `fix` — hold the addition fixed across a `partition` series to understand its effect on different base styles
- `substitute` — if the `add` experiment is successful, consider whether it should replace an existing element (`add → substitute` pathway)
