---
type: operator
symbol: branch
arity: 2
layer: 2
---

# branch — Brewing Algebra Operator

## Signature
```
branch(base: recipe, variable: spec_component) → [variant_A, variant_B, ...variant_n]
```

## What It Does

Generates a family of beers from one shared base recipe, varying one component systematically across the family. The base is fixed; the variable changes per branch. The family is the product, not the individual beer — each member of the family is understood in relation to the others.

`branch` is the operator for product family design. Where `partition` produces variants from one brew day (a split), `branch` designs variants in advance as a deliberate family architecture. The shared base creates coherence across the family; the varying component creates differentiation within it.

**Key question before applying:** Does the varying component create meaningful, legible differentiation? If the difference between branches is imperceptible or unimportant to the market, the family is not coherent — it is a collection of similar beers without a connective thread. The variable must be chosen to create difference that is both perceptible and meaningful.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `base` | The fixed recipe shared across all family members |
| `variable` | The one component that changes across branches |
| `values` | The specific values the variable takes in each branch |
| `family_identity` | The name or concept that frames the family as a unit |

---

## Documented Branches

### ABV / Gravity branch
`branch(base_IPA, variable: gravity)`:
- Session IPA (OG 1.040, 3.5% ABV) — same hop bill, compressed gravity
- Standard IPA (OG 1.065, 6.5% ABV) — base recipe
- Imperial IPA (OG 1.090, 9.5% ABV) — extended gravity

Dogfish Head 60/90/120 Minute IPA is the canonical version: same base, same continuous hopping concept, gravity as the differentiating variable. The 60-minute bitterness at 60 IBU vs. 90-minute at 90 IBU vs. 120-minute at 120 IBU. The family makes each member more legible because the shared concept is visible.

### Hop variety branch
`branch(base_pale_ale, variable: dry_hop_variety)`:
- Pale Ale: Citra (tropical)
- Pale Ale: Mosaic (berry/earth)
- Pale Ale: Simcoe (pine/citrus)
- Pale Ale: Galaxy (peach/passion fruit)

Same base recipe, same process, same yeast; dry-hop variety is the only variable. Each can in the family is explicitly a comparison piece; consumers who buy one can compare against others. The family is an education in hop character.

### Fermentation character branch
`branch(base_wort, variable: yeast_strain)`:
- English: WY1968 (stone fruit, full body, low attenuation)
- American: US-05 (clean, medium body, high attenuation)
- Belgian: WY3787 (spice, phenol, high attenuation)
- Kveik: Voss (tropical ester, very high temperature, fast)

Same wort; yeast as the differentiating variable. A `fix(wort)` series released as a product family.

### Adjunct / Addition branch
`branch(base_stout, variable: secondary_addition)`:
- Original: no secondary addition
- Coffee: cold-brew coffee at 1.5 L/hL post-fermentation
- Vanilla: split vanilla beans at 0.8 beans/L in secondary
- Coconut: toasted coconut at 80 g/L in secondary
- Bourbon barrel: 4 weeks in bourbon barrel

The base stout is a product; each branch is a limited release within the family. The base membership signals quality; the branch signals novelty.

### Format branch
`branch(base_recipe, variable: packaging_format)`:
- Draft only
- Can (330 mL)
- Bottle-conditioned (750 mL)
- Cask (firkin)

Same recipe; different encounter. This is `branch` applied to `stage` — the family variable is a Layer 2 element.

---

## Family as Product Architecture

The branch family is a product architecture decision as much as a recipe decision:

```
Benefits of a branch family:
- Shared brand identity across all members
- Consumer education: the variable is legible because the base is constant
- Range without incoherence: members belong together
- Production efficiency: shared base recipe reduces setup complexity
- Comparison purchase: consumers buy multiple members to compare

Risks of a branch family:
- If the base is poor, all branches inherit the flaw
- The varying component must be chosen carefully; trivial variation produces an incoherent family
- Too many branches dilutes attention; 4–8 is the productive range for a family
```

---

## Limits

**Base quality is non-negotiable:** Every branch inherits the base's character. If the base pale ale has a slight diacetyl note, every branch in the hop variety family will have it. The base must be excellent before branching is productive.

**The variable must be the right variable:** Branching on a variable that produces imperceptible differences defeats the family concept. The variable must produce legible, meaningful differences that consumers can perceive and care about.

**Launch timing:** Releasing all branches simultaneously competes for shelf and tap space. Staggered release (one branch per month for four months) maintains visibility but requires production scheduling for consistent base batches over the release window.

---

## Composes With

- `curate` — a branch family is ideal material for a curated flight: the shared base makes comparison productive
- `fix` — `branch` is a product-level application of `fix`; fixing the base and varying one component is the same logic
- `partition` — produce multiple branches in one brew day by partitioning one batch at a branch point
- `iterate` — each branch can be independently iterated after the initial release; the family evolves branch by branch
