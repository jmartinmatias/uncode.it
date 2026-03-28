---
type: operator
symbol: cross
layer: 1
arity: 2
---

# cross — Brewing Algebra Operator

## Signature
```
cross(domain_A: spec, domain_B: spec) → hybrid_family
```

## What It Does

Runs two fermentation traditions, families, or techniques simultaneously in the same vessel, such that both contribute meaningfully to the finished product. Unlike `substitute` — where one element replaces another — `cross` requires that both domains remain audible in the result. Neither eliminates the other; the output is defined by their interaction.

**Key question before applying:** Can both domains operate simultaneously without one collapsing the other? If domain A's fermentation conditions destroy domain B's fermentable substrate (or organism, or flavor), the cross produces a substitution result, not a hybrid. The test is: can a taster identify both origins in the finished product?

---

## Parameters

| Parameter | What to specify |
|---|---|
| `domain_A` | First tradition, family, or technique (typically L5 or L7) |
| `domain_B` | Second tradition, family, or technique |
| `ratio` | Proportional contribution of each domain (optional; explored by experiment) |

---

## Documented Crossings

### Family × Family

| Domain A | Domain B | Result | Status |
|---|---|---|---|
| Beer (ale) | Wine (grape must) | Grape ale / IGA | Established (Italian craft) |
| Beer (ale) | Mead (honey) | Braggot | Ancient; craft revival |
| Beer (ale) | Cider (apple juice) | Apple ale / cyser-beer | Growing |
| Lambic | Wine grape | Fruit lambic with wine character | Established (Cantillon Saint Lamvinus) |
| Sake | Beer | Koji barley ale | Experimental |
| Kombucha | Beer | SCOBY-fermented grain beer | Experimental |
| Beer | Kvass | Bread-adjunct grain beer | Experimental |

### Tradition × Tradition

| Domain A | Domain B | Result | Status |
|---|---|---|---|
| Belgian complexity (yeast, adjuncts) | German process (lager fermentation) | Belgian-process lager (e.g., lager yeast + candi sugar) | Rare but valid |
| American craft (hop-forward) | Japanese craft (restraint, local botanicals) | Hopped yuzu pale ale | Emerging |
| British real ale (cask, live yeast) | Belgian complexity (bottle conditioning) | Dual-conditioning ale | Experimental |
| Sour tradition (spontaneous) | Nordic farmhouse (kveik) | Kveik-initiated spontaneous fermentation | Experimental |

### Technique × Technique (at L3/L4)

| Domain A | Domain B | Result | Status |
|---|---|---|---|
| Wood-aging | Brett-aging | Brett in barrel | Canonical wild ale production |
| Dry-hopping | Lactobacillus kettle souring | Dry-hopped kettle sour | Established |
| Spunding | High-gravity brewing | Naturally carbonated strong ale | Valid combination |
| Decoction | Open fermentation | Decocted open-fermented ale | German wheat beer tradition |

---

## Ratio Exploration

The ratio of domain A to domain B is one of the most important experimental variables in a crossing. Most crossings have a productive range and zones of collapse at both extremes:

```
cross(beer, wine):
  10% grape → fruited ale (grape is a flavoring, not a co-primary)
  30–50% grape → grape ale (both domains audible)
  70% grape → unusual wine (malt recedes, beer character lost)
  90% grape → wine with slight grain note (beer has collapsed)

productive range: 25–55% grape by fermentable gravity
```

Document the ratio at which each crossing produces the most balanced result. This is an experimental finding, not calculable in advance.

---

## Distinguishing Cross from Substitute

`substitute` and `cross` are easy to confuse. The test:

- **Substitute:** the original element is gone; the replacement performs the same structural role; the result belongs to the original family
- **Cross:** both elements are present and contribute; the result belongs to neither original family or to a new category that names the combination

```
sub(barley, rye) → rye ale (still ale; rye performs barley's role)
cross(ale, lambic) → mixed-fermentation ale (both Saccharomyces character and spontaneous character present)
```

If one domain disappears from the tasting experience, it was a substitution, not a crossing.

---

## Limits

**Organism competition:** When two fermentation organisms are crossed, they compete. Saccharomyces + Brettanomyces: Saccharomyces dominates at pitching, Brett develops slowly in secondary. The cross is sequential, not simultaneous. The timing of each organism's contribution must be managed deliberately. Wild-ale-style crossed fermentations are the canonical managed organism competition.

**pH incompatibility:** A sour beer crossed with a hop-forward beer creates a pH conflict: high hop bitterness is harsh at low pH; low pH bitterness is more acidic and less balanced than intended. The interaction requires either lower IBU or moderate pH (not extreme acidity), or the cross produces an unpleasant combination.

**Regulatory barrier:** Crossing beer with wine (grape ale) may not be legally classified as either beer or wine in some jurisdictions, creating labeling and tax complications. Italian Grape Ale exists in a classification gap in several EU markets.

**Ratio collapse zones:** Every crossing has zones at extreme ratios where one domain eliminates the other. The cross operator only functions in the middle range. Document the productive range experimentally.

---

## Composes With

- `transpose` — after crossing, transpose a technique from one of the source domains to apply to both
- `scale(ratio)` — explore the ratio parameter systematically
- `invert` — invert an assumption about one of the crossed domains within the hybrid (e.g., inv(clarity) applied within cross(beer, wine) → hazy grape ale)
