---
type: operator
symbol: occasion
arity: 2
layer: 2
---

# occasion — Brewing Algebra Operator

## Signature
```
occasion(beer: recipe, context: event | season | social_setting | time_of_day) → occasion_designed_beer
```

## What It Does

Designs a beer with a specific occasion as the primary brief. The occasion defines what the beer must functionally deliver: the drinking context, the social setting, the physical environment, the expected consumption pace and volume, and the time horizon within the drinking session. The beer is a response to the occasion, not a standalone product.

`occasion` treats the drinking context as a design constraint of equal importance to taste. A beer optimal for a summer outdoor festival is a different design from a beer optimal for a winter fireside. Same brewer, same skill — different occasion brief produces a different recipe.

**Key question before applying:** What does the occasion require of the beer? Not in flavor terms, but in functional terms: how much of it will be consumed? Over how long? At what temperature? By people doing what else? The functional requirements define the recipe parameters before any flavor choices are made.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The recipe being designed |
| `context` | The occasion (physical environment, social setting, time, duration) |
| `functional_requirements` | What the occasion demands (session-ability, warmth, refreshment, celebration, contemplation) |

---

## Occasion Typology

### Volume-duration occasions (session occasions)
Long duration, high volume, active environment. The beer must be drinkable across 3–6 pints. Low ABV is a functional requirement, not a preference.

| Occasion | Requirements | Recipe parameters |
|---|---|---|
| Summer outdoor festival | Hydration; heat management; low alcohol; high refreshment | ABV ≤4.5%; CO₂ ≥2.6 vol; IBU 15–25; low residual sweetness |
| Long sporting event (spectator) | Continuity; no alcohol impairment; cost-efficient | Session lager; ABV 3.5–4.5% |
| Work lunch (where appropriate) | Low impairment; pairable with food; appropriate in professional context | ABV ≤3.5%; low bitterness; food-friendly |
| Garden party / picnic | Accessible; social lubricant; wide palatability | Pale ale; wheat beer; fruit beer; ABV 4–5% |

### Warmth occasions (winter, contemplation)
Cold environment; slower drinking pace; warmth as a functional delivery. High ABV, malt-forward, low carbonation.

| Occasion | Requirements | Recipe parameters |
|---|---|---|
| Winter fireside | Warming; contemplative; slow drinking pace | ABV 8–12%; malt-forward; low carbonation; rich texture |
| Christmas / holiday | Celebratory; spiced; seasonal ingredient signal | Winter warmer; spiced ale; barleywine |
| After dinner (digestif-style) | Small volume; complex; dessert-adjacent | Imperial stout; port-style strong ale; 750 mL bottle |

### Celebration occasions
Ceremony, ritual, marking an event. The beer must signal that this is special.

| Occasion | Requirements | Recipe parameters |
|---|---|---|
| Wedding / formal reception | Elegant; widely palatable; food-compatible | Saison; farmhouse ale; light lager |
| Beer dinner (featured position) | Complex; conversation-worthy; distinct | Unusual style; unusual ingredient; limited release |
| Anniversary beer (brewery) | Exceptional; aging potential; marks the occasion | Barrel-aged; vintage-dated; high ABV |
| Toasting beer | Carbonation; bright; celebratory | Farmhouse; sparkling; Belgian tripel |

### Discovery occasions (education, exploration)
The occasion is about learning. The beer is a vehicle for understanding.

| Occasion | Requirements | Recipe parameters |
|---|---|---|
| Tasting class / education | Clarity of character; style-representative; teachable | BJCP-accurate style examples |
| Brewery tour sample | Introductory; widely accessible; brand-representative | Flagship; accessible ABV; house character |
| Pairing dinner | Designed for specific food context | See `pair` operator |

---

## Seasonal Occasion Design (shun)

The Japanese craft tradition formalizes occasion as seasonal: each season has a food culture, an agricultural context, a temperature, and a social ritual. Beer is designed within the season's constraints.

```
Spring (March–May): bamboo shoots, spring greens, cherry blossom; cool but warming
  → Light, herbal, dry; botanicals from local spring forage; ABV 4–5%

Summer (June–August): grilled fish, cold soba, outdoor dining; hot, humid
  → Highly carbonated; refreshing; maximum drinkability; ABV 3.5–5%; cold serving essential

Autumn (September–November): mushroom, root vegetables, harvest foods; cooling
  → Amber, malt-forward, harvest grain; ABV 5–7%; warming without being heavy

Winter (December–February): hot pot, rich stews, fermented foods; cold
  → Dark, warming, rich; aged character; ABV 7–12%; slow sipping pace
```

---

## Limits

**Occasion design vs. market design:** Designing for an occasion produces a specific beer that is optimal for that context and suboptimal for others. A beer designed for outdoor summer festivals is a poor choice for a winter fireside — it feels thin and cold-tasting. Occasion-designed beers have narrower applicability than general-purpose beers.

**Occasion is not always legible on the label:** The consumer must understand the occasion design intent for it to function correctly. "Session pale ale for outdoor drinking" is a legible label; a beer designed for a specific occasion without that communication will be consumed in the wrong context by most buyers.

**Physical environment is often beyond control:** A beer designed to be served at 12°C at a garden party will be served at 2°C if the host uses a standard refrigerator. The occasion design is a recommendation; the actual occasion may differ.

---

## Composes With

- `pair` — occasion and food context often overlap; `occasion` specifies the setting, `pair` specifies the food interaction within it
- `stage` — the occasion's physical environment often dictates the stage: outdoor festival → can; formal dinner → tulip glass at cellar temp
- `restrict` — occasion design imposes restrictions (ABV cap for session occasions; carbonation requirement for celebrations) that function as `restrict` parameters
- `narrate` — communicating the occasion design is a `narrate` operation; the label, name, and description tell the consumer when to drink the beer
