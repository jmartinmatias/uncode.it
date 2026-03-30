---
type: operator
symbol: dilute
arity: 2
layer: 1
---

# dilute — Brewing Algebra Operator

## Signature
```
dilute(beer: high_gravity_beer, ratio: float, target: [abv | og | flavor_profile]) → target_gravity_beer
```

## What It Does

Reduces a high-gravity beer to a target gravity or ABV through post-fermentation water addition. `dilute` makes high-gravity (HG) brewing an explicit design variable: brew at 1.5× or 2× target gravity, ferment fully, then blend with de-aerated water at packaging to reach the target specification. This is the standard commercial high-gravity brewing technique used by large-scale breweries for efficiency, flexibility, and consistency.

`dilute` is structurally distinct from `scale` (which scales the recipe process) and from `blend` (which blends two different beers). `dilute` applies a *post-fermentation transformation* to a single beer: the finished beer's ABV, body, and concentration are reduced through controlled water addition.

The key experimental question is whether high-gravity + dilution produces equivalent or superior flavor to target-gravity brewing. The common hypothesis — that HG fermentation + dilution produces a cleaner, more consistent beer than direct target-gravity fermentation — has mixed support in the craft sector; `dilute` enables systematic testing.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The high-gravity source beer, fully fermented; specify OG, FG, and actual ABV before dilution |
| `ratio` | Volume of water per volume of beer (e.g., 0.5:1 means 1 part water per 2 parts beer, reducing to ~67% of original ABV) |
| `target` | The intended output specification: ABV (most common), or flavor profile (when ratio is determined by taste rather than calculation) |

---

## Composes With

**`scale`** — `scale` up the recipe to high-gravity, then `dilute` back to target; the two-operator composition implements high-gravity brewing as a deliberate strategy

**`partition`** — dilute the same base beer to multiple target gravities; produces a session, standard, and export strength from one batch

**`blend`** — dilution with water is a special case of blending (blending with a zero-flavor component); distinguishing from `blend` with another beer

---

## When to Use `dilute` vs. Other Operators

| Situation | Correct operator |
|---|---|
| Post-fermentation water addition to reduce ABV | **`dilute`** |
| Scaling the recipe to a different gravity target | `scale` |
| Blending two different beers | `blend` |
| Restricting a recipe parameter (e.g., reducing IBU floor) | `restrict` |

---

## Failure Modes

- **Flat or thin character** — excessive dilution strips body and mouthfeel; the dilution ratio must account for the perception of fullness, not just ABV math; conduct sensory trials at multiple ratios
- **DO pickup** — water addition introduces dissolved oxygen; flat, oxidized character results; de-aerate water before addition; confirm DO protocol
- **Inconsistent ratio** — small-scale dilution is difficult to control precisely; volume measurement errors compound; use in-line density measurement or duplicate gravity readings
- **Yeast autolysis contribution** — HG fermentation under osmotic stress can increase autolysis character; if the diluted beer tastes meaty or sulfuric, the HG fermentation produced off-flavors that dilution exposed rather than masked
