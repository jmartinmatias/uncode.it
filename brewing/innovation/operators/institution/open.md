---
type: operator
symbol: open
arity: 1
layer: 3
---

# open — Brewing Algebra Operator

## Signature
```
open(recipe: spec) → published_recipe
```

## What It Does

Publishes the full recipe — grain bill, hop schedule, yeast strain, water profile, process parameters — as a public artifact. The recipe becomes a shared resource. The act of publication is itself a product and positioning decision: it signals transparency, confidence, and a specific relationship with the homebrewing community.

`open` does not mean the brewery gives up commercial advantage. It means the brewery's competitive advantage is explicitly declared to be not in the recipe's secrecy. Open breweries bet on execution, relationships, and experience as their durable advantages — not on recipe opacity.

**Key question before applying:** What is the competitive model? If the brewery believes its competitive advantage is recipe secrecy, `open` is counterproductive. If the brewery believes its competitive advantage is execution, relationship, freshness, equipment, and house culture — factors that cannot be replicated by publishing the recipe — then `open` is a statement of that position.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `recipe` | The recipe being published |
| `completeness` | Full specification (all parameters) vs. partial (inspiration-level, not exact) |
| `medium` | Where it is published (label, website, book, magazine, community forum) |
| `license` | Any restrictions on commercial use of the published recipe |

---

## What Gets Published

### Full specification (genuine open)
All parameters needed to reproduce the beer:
- Grain bill with exact percentages and maltster
- Hop schedule with variety, quantity, and addition timing
- Yeast strain (supplier name and strain number)
- Water profile (target mineral concentrations in ppm)
- Mash temperature, rest duration, mash thickness
- Boil duration, boil volume
- Fermentation temperature, primary duration, dry-hop parameters
- Packaging parameters (CO₂ volumes, priming rate if applicable)

### Inspiration-level (partial open)
Sufficient to understand the design intent and approach; insufficient to reproduce exactly:
- Grain categories without exact percentages ("Munich, Pilsner, a touch of crystal")
- Hop varieties without quantities or timing
- Yeast genus without strain ("an English ale yeast")

### Clone kit (commercial open)
The brewery produces and sells a kit containing the recipe's ingredients in the correct proportions. The recipe is open in the sense that the kit contains it, but access is mediated by purchase.

---

## Documented Open Releases

### Sierra Nevada Pale Ale (1986 onwards)
Recipe published in multiple homebrewing books and on request. The beer defined American pale ale. Publishing the recipe positioned Sierra Nevada as a pillar of the craft beer community — not a company protecting secrets, but one confident that its execution cannot be replicated at home. The published recipe has never damaged Sierra Nevada's commercial position.

### Dogfish Head recipe publications
Sam Calagione has published recipes in books (Extreme Brewing, Brewing Up a Business). The recipes function as marketing; readers who can brew the beer at home become ambassadors; readers who cannot are motivated to visit or purchase.

### BrewDog clone kit program
BrewDog published recipes for their flagship beers and sold clone kits. Later, they published all recipes as part of their "transparency" positioning. The move was as much brand strategy as genuine openness — the recipes existed to be seen and shared, not just to be brewed.

### Homebrew competitions → open publication
Some breweries run homebrewing competitions where the winning recipe is brewed commercially. The winning recipe is published alongside the commercial release. The community is both source and audience.

---

## Open as Competitive Signal

Publishing a recipe sends several signals simultaneously:
1. **Confidence in execution:** "You can have this recipe; you still cannot make what we make with it"
2. **Community membership:** "We are part of the homebrewing tradition that built craft beer"
3. **Transparency:** "We have nothing to hide about what is in our beer"
4. **Education:** "We want more people to understand and appreciate what we do"

The signal is strongest when the recipe is genuinely full (not sanitized), when the brewery is known for quality, and when the community can verify the recipe produces the stated result.

---

## Limits

**The recipe is not the product:** A brewer who publishes their recipe is betting that the recipe is not what makes the beer good. If the recipe IS what makes the beer good (a truly unique formula, a proprietary process step), publishing it gives the advantage away. Most breweries overestimate how much of their product is in the recipe and underestimate how much is in the execution.

**Community reception:** Publishing a recipe that homebrewers find difficult to reproduce (requires commercial equipment, proprietary yeast not commercially available, process steps only viable at scale) produces frustration rather than goodwill. The published recipe should be realistically replicable by the target audience.

**Partial publication is often detected:** A "published" recipe that omits key details (the actual yeast strain used, the exact water chemistry, the specific dry-hop protocol) will be identified as incomplete by experienced brewers. Partial publication signals insecurity rather than transparency.

---

## Composes With

- `narrate` — the published recipe is a narrative artifact; the story of why this recipe was developed, what it represents, and how to interpret it
- `collab` — many collaboration beers have both brewers' recipes published; the open recipe is part of the collaboration's public character
- `community` — `open` and `community` compose naturally: publishing the recipe invites community engagement, homebrew versions, and feedback
- `seed` — the open recipe, if homebrewed by a community member, may produce feedback that seeds a future `iterate` cycle
