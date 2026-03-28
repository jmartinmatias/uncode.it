---
type: operator
symbol: stage
arity: 2
layer: 2
---

# stage — Brewing Algebra Operator

## Signature
```
stage(beer: finished_recipe, format: vessel | carbonation | temperature | service_method) → staged_variant
```

## What It Does

Holds the recipe fixed and varies the presentation format. The vessel, serving temperature, carbonation method, and delivery format are design variables independent of the recipe itself. A single beer, staged differently, produces multiple distinct products from the same liquid.

`stage` recognizes that the encounter with a beer is not determined by the liquid alone. The format shapes carbonation level, aroma volatility, mouthfeel, and temperature — all of which change flavor perception significantly. The same recipe on cask and in a nitrogen-pushed can are not the same drinking experience.

**Key question before applying:** What does this format change about the sensory experience? If the format change produces no perceptible difference in the finished product, `stage` is not the productive operator — the format is irrelevant. Stage is productive when format meaningfully alters the drinking experience.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The finished recipe being staged |
| `format` | The presentation variable being changed |
| `sensory_mechanism` | How the format change alters the drinking experience |

---

## Documented Stagings

### Carbonation format

| Format | CO₂ volumes | Sensory effect | Canonical use |
|---|---|---|---|
| Cask (real ale) | 0.8–1.2 vol | Low carbonation; soft mouthfeel; less CO₂ bite; aroma released more freely | British bitter, mild |
| Standard keg | 2.2–2.6 vol | Moderate carbonation; standard mouthfeel | Most lager, pale ale |
| High-carbonation keg | 2.8–3.2 vol | High CO₂; cleansing; cuts richness | Wheat beer, saison |
| Nitro keg (75% N₂ / 25% CO₂) | 0.5–1.0 vol CO₂; N₂ dissolved | Creamy, dense head; very low carbonation bite; smooth mouthfeel | Stout; nitro pale ale |
| Bottle conditioned | 2.0–3.5 vol (variable) | Yeast sediment; evolving character; natural carbonation texture | Belgian ale, hefeweizen |
| Forced-carbonate bottle/can | Precise target | Consistent; no sediment | Commercial production standard |

### Serving temperature

| Temperature | Effect | Canonical style |
|---|---|---|
| 2–4°C | High carbonation apparent; aroma suppressed; bitterness muted; malt recedes | Ice-cold lager |
| 6–8°C | Carbonation perceptible; aroma emerging; hop character present | American craft; cold IPA |
| 10–12°C | Cellar temperature; full aroma release; bitterness prominent; malt expressive | British real ale; Belgian ale |
| 14–16°C | Aroma maximum; carbonation soft; alcohol warming apparent | Barleywine; imperial stout; gueuze |
| 18–20°C | Flat-perceived carbonation; alcohol dominant; some styles become unpleasant | Limit for most styles |

### Vessel format

| Vessel | Effect on drinking experience |
|---|---|
| Pint (nonic, shaker) | Volume; aroma headspace minimal; standard encounter |
| Tulip / goblet | Concentrated aroma; cupped for retention; elevated perception |
| Snifter | Maximum aroma concentration; small volume; sipping pace enforced |
| Flute | Carbonation visible; aroma focused; effervescence prominent |
| Dimple mug | Thermal mass; slow temperature rise; glass texture affects grip |
| Ceramic / clay | Opaque; no visual; porous surface may affect aroma; historical context |
| Wooden cup (kuksa) | Character from wood; no visual; tactile encounter |

### Dispense method

| Method | Effect |
|---|---|
| Gravity (cask tap) | Minimal agitation; no pump character; cellar temperature |
| Hand pump (beer engine) | Agitation via pump stroke; aeration; foam structure from sparkler |
| Pressurized keg tap | Consistent; CO₂ or mixed gas maintains carbonation |
| Inverted bottle (Belgian pour) | Controlled sediment inclusion; ritual element |
| Cascade pour (nitro) | Slow pour into tilted glass; nitrogen bubble cascade; dense head |

---

## Same Beer, Different Products

The Guinness Draught is the canonical example: the same recipe produces a dramatically different product in cask, keg, and nitrogen-widget can. Each is marketed differently. The format is the product differentiation, not the recipe.

British real ale tradition built an entire industry around `stage` — the same beer served from different vessels at different cellar temperatures, through different sparkler configurations, was understood to be a different encounter with the same beer.

---

## Limits

**Format does not fix recipe flaws:** If the base recipe has an off-flavor (diacetyl, DMS, acetaldehyde), staging it differently does not remove the flaw. Format amplifies and transforms good character; it does not create good character from bad raw material.

**Stability requirements vary by format:** Bottle-conditioned beer requires live yeast in stable condition at packaging. Nitro requires nitrogen-compatible kegging infrastructure. Cask requires cellar conditions at point of service. The format imposes infrastructure requirements on the brewer and on the venue.

**Temperature staging requires customer cooperation:** The recommended serving temperature for a barleywine is 14–16°C. Most bar refrigerators are set at 2–4°C. The brewer can specify the ideal temperature, but the serving venue determines the actual encounter. Temperature staging is partially beyond the brewer's control.

---

## Composes With

- `pair` — `stage` and `pair` compose to define the full encounter: format + food context together
- `curate` — within a curated flight, `stage` can vary across beers (different carbonation, temperature, vessel) to amplify contrast between flight positions
- `unfold` — the same beer staged at bottle-conditioning at month 1, month 6, and month 24 is an `unfold` built from three `stage` encounters
