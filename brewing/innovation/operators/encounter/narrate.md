---
type: operator
symbol: narrate
arity: 2
layer: 2
---

# narrate — Brewing Algebra Operator

## Signature
```
narrate(beer: recipe, story: concept | provenance | person | place | event) → contextualized_product
```

## What It Does

Assigns a story, concept, or provenance to a beer as an explicit product component. The narrative is not decoration — it is a layer of meaning that the consumer encounters alongside the liquid. The beer and the story are consumed together; the story shapes how the beer is tasted and remembered.

`narrate` does not change the recipe. It changes the context within which the recipe is encountered. The same liquid with two different narratives produces two different consumer experiences — the story activates attention, expectation, and interpretation that the liquid alone cannot produce.

**Key question before applying:** Is the story true, specific, and verifiable? Generic narrative ("crafted with passion," "small-batch artisan") produces no signal because it cannot be verified and applies to everything. Specific narrative ("brewed with honey from hives on the roof of this building," "a reconstruction of a 2,700-year-old Phrygian recipe analyzed from residue in King Midas's drinking vessels") is verifiable and specific. Specificity is the operative requirement.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The recipe being given a narrative |
| `story` | The specific narrative: concept, provenance, person, place, or event |
| `specificity` | The verifiable, particular details that make the narrative credible |
| `communication` | How the narrative is delivered: label, signage, QR code, staff training, storytelling |

---

## Narrative Types

### Provenance narrative
Where the ingredients came from, and why that origin matters.

- "All hops grown within 20 miles of this brewery — the farm name is on the label"
- "Barley malted by a single family maltster in Somerset; same malt family since 1880"
- "Water drawn from the same chalk aquifer that feeds the Chalk Stream trout; unmodified"
- "Honey from hives maintained on the rooftop since the brewery opened"

Provenance narratives make supply chain transparency into a product feature. The consumer who cares about origin can verify; the consumer who does not can ignore it without loss.

### Archaeological / historical narrative
A recipe reconstructed from historical evidence, archaeological analysis, or oral tradition.

- Dogfish Head Ancient Ales series: Midas Touch (Phrygian, 2700 BCE), Chateau Jiahu (9,000-year-old Chinese recipe), Theobroma (Aztec cacao-honey-chili beer). Each is based on chemical analysis of residues; the narrative is the archaeological research.
- Ron Pattinson historical reconstructions: specific dates, specific gravity readings from brewing records
- A farmhouse ale brewed according to the house tradition of a named 18th-century farmhouse

Archaeological narrative requires documented evidence. The specificity is the credibility.

### Person narrative
The beer is connected to a specific person — a collaborator, a historical figure, a local character.

- Collaboration with a specific chef: the dish they described is the beer's brief
- A beer honoring a founder or mentor: their influence is documented on the label
- A recipe from a named homebrewer who won a competition and had the recipe produced commercially

Person narratives create identification. The consumer relationship is triangulated through the named person.

### Place narrative
The beer is explicitly from and about a specific place.

- "This water profile is a recreation of the water at Pilsen, Bohemia, at the founding of Pilsner Urquell in 1842"
- "Every ingredient grown within the county boundary"
- "Brewed in the building that was the original town hall; the copper kettle is the original"

Place narratives are strongest when the place is specific, verifiable, and meaningful to the consumer. Generic "local" claims are weak; named, specific places with documented significance are strong.

### Concept narrative
The beer embodies or explores an idea.

- "This beer is an argument that bitterness is not a requirement for an IPA"
- "A beer designed specifically for oysters: low bitterness, high acidity, mineral finish"
- "The question: what does a lager taste like if you use ale yeast but lager process?"

Concept narratives position the beer as an intellectual or aesthetic proposition. They invite the consumer to evaluate the beer's success at its stated goal.

---

## Documented Narrate Applications

### Dogfish Head Ancient Ales
The narrative is the product concept. Each beer in the series is a peer-reviewed archaeological reconstruction. The story is published in academic papers; the recipe is on the label; the collaboration with archaeologist Dr. Patrick McGovern is documented. The narrative is specific, verifiable, and the reason the series exists.

### Cantillon (Brussels wild ale tradition)
The brewery's narrative is Brussels terroir, spontaneous fermentation, and 100+ years of unbroken practice. The narrative is told through the building (visitors can see the coolship), the production schedule (winter-only cooling), and the label (handwritten batch codes). No advertising; the narrative is delivered by the product and the visit.

### Thornbridge Jaipur IPA
Named after Jaipur, India — not because the beer has any Indian ingredients, but because the concept of IPA is historically about the voyage to India. The name is an explicit narrative claim. Contested by those who consider it appropriation; defended by those who consider it historical reference.

---

## Limits

**Generic narrative is noise:** "Brewed with passion by a dedicated team of artisans" tells the consumer nothing. It is noise. Narrative requires specificity. Every brewery claims passion; few have a named archaeologist and a peer-reviewed paper. The signal requires something specific and unusual.

**Narrative must be deliverable at point of encounter:** If the narrative is complex (5 paragraphs of history), it must be delivered through a medium the consumer will actually engage with at the drinking moment — a QR code that nobody scans is not a narrative delivery mechanism. Staff who can tell the story in 30 seconds is.

**Narrative that oversells creates backlash:** If the story claims something the beer cannot deliver ("the most complex beer in the world"), the narrative creates expectations the liquid cannot meet. Narrative must be calibrated to what the beer actually achieves.

---

## Composes With

- `reclaim` — every `reclaim` operation produces a narrative by definition; the reconstruction story is the product
- `collab` — collaborations always have a narrative (who the collaborator is, why this combination); `narrate` formalizes it
- `limit` — limited releases require a narrative to explain why they are limited and why that matters
- `curate` — a curated flight without a guiding narrative is just beers in a row; `narrate` transforms it into a journey with a story
