---
type: operator
symbol: restrict
arity: 2
layer: 1
---

# restrict — Brewing Algebra Operator

## Signature
```
restrict(variable: spec_component, rule: constraint) → constrained_design_space
```

## What It Does

Deliberately imposes a constraint on the design space that is not externally required. The brewer chooses to narrow their own available options. The restriction is a self-imposed rule — a design commitment that rules out a class of solutions before the recipe is designed.

`restrict` is the inverse of `free`. Where `free` releases a constraint to expand the design space, `restrict` adds a constraint to compress it. Productive restrictions force creative problem-solving within a narrower space, often producing more refined or coherent results than open-ended design.

**Key question before applying:** Will this constraint force a better solution, or will it merely eliminate good options? Productive restrictions are those that remove easy answers and require the brewer to solve harder problems. Unproductive restrictions eliminate entire solution families without improving the remaining options.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `variable` | The spec component being constrained |
| `rule` | The specific constraint being imposed |
| `motivation` | Why this constraint is productive (aesthetic, sourcing, philosophical, market) |

---

## Documented Restrictions

### Ingredient restrictions

| Variable | Rule imposed | Motivation | Result |
|---|---|---|---|
| Ingredients | Reinheitsgebot compliance (water, malt, hops, yeast only) | Market signal; philosophical purity | Eliminates adjunct solutions; forces malt and hop mastery |
| Malt origin | Single maltster or single origin only | Terroir focus; supply chain transparency | Every batch exposes that source's character; no blending out |
| Hops | Single variety only | Variety transparency; hop education | The variety's character cannot be hidden or balanced out |
| Yeast | House strain only, no external sourcing | Identity; consistency; competitive differentiation | Forces yeast management mastery; drift becomes catastrophic |
| Water | Local water only, no mineral additions | Regional expression | The water profile determines the style range |

### Process restrictions

| Variable | Rule imposed | Motivation | Result |
|---|---|---|---|
| Boil duration | 60 minutes maximum | Energy efficiency; clarity target | Eliminates extended boil complexity; limits Maillard development |
| Fermentation time | Release within 21 days | Freshness focus; cash flow | Forces styles that complete quickly; no barrel aging |
| ABV | 4.5% maximum for all beers | Session philosophy; responsible drinking | Eliminates high-gravity styles entirely |
| Filtration | No filtration allowed | Live beer philosophy; texture | Forces yeast management at packaging |
| Pasteurization | No pasteurization | Live beer commitment | Requires refrigerated distribution; limits shelf life |

### Sourcing restrictions

| Variable | Rule imposed | Motivation | Result |
|---|---|---|---|
| All ingredients | Local only (defined radius: 50km, 100km) | Local economy; terroir; marketing | Limits available varieties; creates genuine regional character |
| Packaging | No plastic; glass and steel only | Environmental position | Eliminates bag-in-box, PET; constrains format range |
| Energy | Renewable only | Carbon commitment | Changes brewing schedule (solar brewing window) |

### Market restrictions

| Variable | Rule imposed | Motivation | Result |
|---|---|---|---|
| Distribution | Taproom only | Direct relationship focus | Eliminates wholesale infrastructure; limits audience |
| Release | Cask only | Real ale philosophy | Eliminates packaged product; requires on-site service |
| Scale | Batch size ≤ 500L | Artisan identity | Limits capital investment; maximizes variety |

---

## Restriction as Creative Constraint

The Reinheitsgebot is the canonical restrict operator applied at a tradition level. It removed adjuncts from the solution space, which forced German brewers to develop exceptional lager yeast management, water chemistry understanding, and process precision. The restriction produced the German lager tradition — not despite the constraint, but because of it.

Sonnet composition with fixed form (haiku, sonnet) is the structural analog: the constraint forces precision that free verse does not require.

The productive mechanism:
1. Restriction eliminates easy solutions (adjuncts, additives, workarounds)
2. The remaining solution space is harder to navigate well
3. Solving harder problems produces more developed skill
4. The skill accumulation differentiates the brewer

---

## Restrict vs. Fix vs. Free

```
free(constraint) → removes a constraint; expands the available space; brewer decides what to do with it
restrict(variable, rule) → adds a constraint; compresses the available space; brewer must solve within it
fix(variable) → holds one variable constant for learning purposes; the constraint is temporary and experimental
```

`restrict` produces permanent design commitments. `fix` produces temporary experimental constraints. `free` removes existing constraints.

---

## Limits

**Arbitrary restrictions produce arbitrary results:** A restriction must be chosen because it is productive — because working within it develops something valuable. An arbitrary restriction (no yellow malt, no hop additions on Tuesdays) produces no benefit. The restriction must have a coherent motivation.

**Market perception gap:** Some self-imposed restrictions that the brewer considers virtues may not be legible to the market. "Local ingredients only" is valuable to some consumers; invisible to others. The restriction is only a market signal if it can be communicated and understood.

**Compounding restrictions:** Multiple simultaneous restrictions rapidly compress the design space to a very small set. `restrict(ingredients, local) ∘ restrict(process, no_filtration) ∘ restrict(ABV, ≤4.5%)` may leave very few viable recipes. Design the restriction set carefully before committing.

---

## Composes With

- `free` — `restrict ∘ free` is a rebalancing: release one constraint while adding another of similar scope, shifting the design space rather than compressing or expanding it
- `fix` — after restricting the ingredient space, `fix` one variable within the restricted space to understand it deeply
- `invert` — `restrict` can implement an inversion: `inv(adjunct_use) → restrict(ingredients, Reinheitsgebot)`
