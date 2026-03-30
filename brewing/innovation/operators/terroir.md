---
type: operator
symbol: terroir
arity: 2
layer: 1
---

# terroir — Brewing Algebra Operator

## Signature
```
terroir(ingredient: [grain | hops | yeast | water], provenance_variable: [region | maltster | farm | vintage | harvest]) → provenance_differentiated_ingredient
```

## What It Does

Holds the botanical variety or ingredient type constant while varying place of origin, producer, or harvest as the design variable. `terroir` is structurally distinct from `substitute` (which changes the variety or type) — `terroir` fixes the variety and changes the provenance. The same hop variety from Hallertau versus New Zealand versus Yakima Valley is not the same ingredient in practice; the same malt variety from two different maltsters producing to different specifications is not the same ingredient. `terroir` names this design space explicitly.

The operator maps the brewing equivalent of wine terroir — the observation that where and how an ingredient was grown produces perceptible and reproducible differences in the finished beer. Unlike wine, where terroir is taken as a given, brewing culture has historically treated raw materials as commodities defined by type, not by provenance. `terroir` makes provenance a first-class experimental variable.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `ingredient` | The ingredient whose provenance is being varied: grain (variety, maltster, farm, vintage), hops (variety, region, farm, harvest year), yeast (strain, lab, generation), water (source, mineral profile) |
| `provenance_variable` | What changes: region of origin, specific maltster or hop farm, harvest year, production method (floor malting vs. drum malting, etc.) |

---

## Composes With

**`fix`** — define a reference brew using one provenance, then apply `terroir` to test an alternative; `fix` provides the baseline without which `terroir` differences cannot be measured

**`partition`** — split a single batch across multiple provenance variants; the cleanest experimental design for `terroir` — same wort, same brew day, different ingredient sources in parallel fermentors

**`substitute`** — if a `terroir` trial reveals that the alternative provenance is superior, the natural next operator is `substitute` to replace the default source

**`sequence`** — test the same provenance over multiple vintages; the time series of `terroir` results across harvests

---

## When to Use `terroir` vs. Other Operators

| Situation | Correct operator |
|---|---|
| Same variety, different origin / producer / harvest | **`terroir`** |
| Different variety (Centennial → Citra) | `substitute` |
| Adding a local or novel ingredient | `add` |
| Testing the beer's change over time | `unfold` |

---

## Failure Modes

- **Supply chain instability** — ingredient provenance is not always controllable; a supplier may source from multiple farms within a stated region; confirm single-origin supply before committing to a `terroir` design
- **Vintage variation swamping signal** — if `terroir` trials span multiple harvests, vintage variation may be larger than provenance difference; control for harvest year when possible
- **Brewing process noise** — small-scale `terroir` experiments are sensitive to process variability; keep all other parameters identical to the reference; a single brewday should produce the `terroir` comparison, not separate brew sessions
- **Undifferentiated result** — some ingredients show no perceptible provenance difference at normal use rates; the operator is not always productive; define a minimum perceptible difference criterion before concluding the experiment
