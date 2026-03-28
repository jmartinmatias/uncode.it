---
type: operator
symbol: sub
layer: 1
arity: 2
---

# substitute — Brewing Algebra Operator

## Signature
```
sub(target: spec_component, replacement: spec_component) → recipe_variant
```

## What It Does

Replaces one element at a defined structural position with a functionally equivalent or structurally analogous alternative. The surrounding recipe stays fixed; only the target changes. The result is a variant of the base recipe with the replacement's characteristic properties substituted in.

**Key question before applying:** What function does the target serve in the recipe? The replacement must be capable of serving the same function — or the operator must be combined with structural changes to accommodate the functional difference.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `target` | The specific ingredient, organism, or process element being replaced |
| `replacement` | The alternative; must be at the same structural level |
| `base` | The recipe or spec the substitution is applied to |

---

## Application Domains

### Substrate substitution
Replace the fermentable base with an alternative grain or non-grain fermentable.

| Target | Replacement | Result | Historical example |
|---|---|---|---|
| Barley malt | Rye malt | Rye ale or rye lager | Roggenbier, American rye |
| Barley malt | Wheat malt | Wheat beer | Hefeweizen, witbier |
| Barley malt | Corn/rice | Lighter body, less malt flavor | American adjunct lager |
| Barley malt | Oats | Silky body, haze-positive proteins | Oatmeal stout, NEIPA grist |
| Barley malt | Bread (pre-gelatinized) | Kvass | Eastern European tradition |
| Fresh grain | Malted grain | Gelatinized starch, different flavor | Standard mash vs. raw grain mash |

### Organism substitution
Replace the fermentation organism while holding the recipe fixed.

| Target | Replacement | Result | Historical example |
|---|---|---|---|
| S. cerevisiae ale strain | Kveik | Faster fermentation, tropical esters | Nordic-inspired ales |
| S. cerevisiae ale strain | S. pastorianus | Lager character from same recipe | — |
| S. cerevisiae | Wine yeast (EC-1118) | Higher attenuation, neutral character | Dry-hopped wine-yeast ales |
| S. cerevisiae | Brettanomyces | Funk, barnyard, slow secondary | 100% Brett fermentation |
| S. cerevisiae | Lachancea thermotolerans | Lactic acid co-production | Acidic ales without bacteria |
| S. cerevisiae | Koji (A. oryzae) | Parallel saccharification | Koji beer |

### Bittering agent substitution
Replace hops with pre-hop or alternative bittering agents.

| Target | Replacement | Result |
|---|---|---|
| Hops | Yarrow | Herbal bitterness, medicinal; historic gruit |
| Hops | Heather tips | Floral, earthy; Scottish gruit tradition |
| Hops | Juniper | Piney, resinous; Nordic farmhouse |
| Hops | Grains of paradise | Warm spice, peppery bitterness |
| Hops | Wormwood | Intensely bitter, herbal; historic |
| Hops | None | Sweet, malt-only; mead-adjacent beers |

### Water substitution
Replace the base water profile, changing the mineral environment.

| Target | Replacement | Result |
|---|---|---|
| Soft water (Pilsen profile) | Hard sulfate water (Burton profile) | Bitterness accentuated, drier |
| Municipal treated water | RO water + mineral build | Precise recipe-specific profile |
| Standard water | Wort from previous batch | Parti-gyle second-runnings basis |

---

## Limits

**Functional mismatch:** If the replacement cannot perform the same function as the target, the substitution produces failure rather than a variant. Sub(hops, coriander) for bittering fails if the recipe depends on iso-alpha acids for bitterness — coriander provides aroma and spice but minimal bittering. The substitution is only valid if the replacement serves the same functional role.

**Co-dependence breakage:** Some elements are co-dependent with others in the recipe. Sub(barley malt, rye) in a single-infusion recipe may cause a stuck lauter because rye lacks the husk structure that creates the grain bed filter. The substitution requires a concurrent change (add rice hulls, use vorlauf more carefully). Always check Interactions in the base spec.

**Diminishing signal:** Substituting in a complex recipe may produce no perceptible delta because the replacement's character is masked by other elements. Sub(base_malt, heritage_variety) in a 12-ingredient imperial stout will produce no signal. The operator is more productive when applied to simple, low-ingredient recipes where the substituted element has high signal.

---

## Composes With

- `fix(variable)` — substitute at one structural position while fixing all others; produces clean single-variable exploration
- `scale(quantity)` — substitute and then scale the replacement quantity to find the optimal expression
- `cross` — substitute is the degenerate case of cross where one domain completely replaces the other; when both domains must coexist, use `cross` instead
