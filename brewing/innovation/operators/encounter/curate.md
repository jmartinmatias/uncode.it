---
type: operator
symbol: curate
arity: 2
layer: 2
---

# curate — Brewing Algebra Operator

## Signature
```
curate(beer_set: [recipe], sequence: ordering_principle) → flight_experience
```

## What It Does

Designs a tasting flight as a unit. The individual beers are secondary to the designed progression — the sequence creates meaning that no single beer in the flight possesses alone. The journey is the product.

`curate` treats a set of beers as compositional material, the way a film editor treats individual shots. Each beer in the flight is a moment; the sequence of moments is what the taster experiences. The ordering principle — the logic of progression — is the design decision.

**Key question before applying:** What arc does this flight describe? A curated flight should move somewhere — it should have a beginning, development, and resolution. If the order of the beers is arbitrary (any sequence produces the same experience), the flight is a collection, not a curation.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer_set` | The beers available for inclusion in the flight |
| `sequence` | The ordering principle (what arc the flight describes) |
| `size` | Number of positions in the flight (typically 4–8 for tasting; 2–3 for pairing) |
| `palette_reset` | Whether and where in the sequence palate-cleansing is designed in |

---

## Ordering Principles

### Intensity arc (most common)
Progress from lowest to highest intensity so each beer does not suppress perception of the next.
- ABV: session → standard → strong → extreme
- Bitterness: low → moderate → high → very high
- Color / roast: pale → amber → dark → black
- Flavor intensity: delicate → balanced → full → extreme

Violation of the intensity arc suppresses later beers — a very bitter IPA before a delicate Pilsner makes the Pilsner taste thin and watery.

### Contrast arc
Alternating high-contrast positions to heighten perception of each beer's character.
- Clean → funky → clean → funky
- Sweet → bitter → sweet → bitter
- Carbonated → still → carbonated → still

Contrast arcs are more demanding than intensity arcs; poorly chosen contrast pairs produce palate fatigue.

### Narrative arc
Progression follows a story: time (historical → modern), geography (coast to coast), style evolution (ancestor → descendant → inversion), or technique (same base × different operator applications).
- Historical: Burton ale (1800s) → IPA (1850s) → American IPA (1980s) → NEIPA (2015s): the arc of hop-forward beer
- Operator: same base wort → pitched with Saccharomyces / Brett / LAB / kveik: a `partition` series as a curated flight
- Terroir: same recipe, same process, different water profiles

### Pairing arc (for dinner flights)
Each beer is designed for the course that precedes it. The beer arc follows the food arc.
- Aperitif: effervescent, low ABV, dry
- First course (light): delicate, low bitterness
- Main (rich): cutting bitterness or complementary weight
- Cheese: strong, sweet, or sour
- Dessert: sweet or high ABV

---

## Documented Curations

### BJCP competition flight
Judges taste within one style category, from lightest to fullest expression within the style. The curation principle is intra-style comparison.

### Taproom tasting flight (standard)
4–6 beers, arranged light to dark, 4 oz pours. The taproom staff design the sequence. Common weak point: the sequence is designed to represent the brewery's range, not to create a progressive experience.

### Vertical tasting (same beer, multiple vintages)
`curate([vintage_1, vintage_2, vintage_3, vintage_4], sequence: chronological or reverse-chronological)`:
- Chronological: taste the beer's evolution in real time; the arc is time
- Reverse: taste the most recent first, then trace backward; each prior vintage reads as a predecessor

### Operator series as curated flight
After a `partition` series or `fix` series:
- `curate([control, substitute_A, substitute_B, substitute_C], sequence: [control_first_as_reference])`: tasting the experimental results in sequence reveals the contribution of each substitution more clearly than tasting any one in isolation

---

## Limits

**Palate fatigue is cumulative:** After 6–8 beers, palate sensitivity declines regardless of sequence design. High-IBU or high-ABV beers early in the flight accelerate fatigue. Sequence design must account for fatigue rate, not just flavor arc.

**Pour size matters:** A curated flight of 8 × 8 oz pours is not a tasting — it is a drinking session. For genuine perception and comparison, pours should be 2–4 oz. Larger pours blunt the intended experience.

**The brewer controls only part of the experience:** The sequence is designed, but the taster's pace, distraction level, and prior palate history are not controlled. A curated flight in a noisy taproom is a different experience from the same flight in a quiet tasting room.

---

## Composes With

- `pair` — a curated pairing dinner is a `curate` operation where the sequence logic is determined jointly by beer arc and food arc
- `stage` — within a flight, `stage` can vary (different temperatures, vessels, or carbonation levels across positions) to amplify contrast
- `narrate` — the story of the flight is the `narrate` operation; `curate` provides the sequence; `narrate` provides the explanation
- `branch` — a `branch` family (one base, multiple variants) is ideal material for a curated flight: the shared base makes differences perceptible
