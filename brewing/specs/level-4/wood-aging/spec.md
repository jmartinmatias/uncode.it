---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: tap
---

# Wood-Aging — L4 Brewing Pattern

## Primitive
The deliberate contact of finished beer with oak or other wood — via spirals, cubes, chips, staves, or barrels — to extract tannin, vanilla, coconut, and toasted wood character, and optionally to absorb the residual flavors of a barrel's previous contents (bourbon, wine, rum, brandy).

## Role
Wood is an active ingredient. It is not a passive vessel. The cellular structure of oak contains lignin (which hydrolyzes to vanillin during toasting), hemicellulose (which produces furfural and other wood sugars), and tannins (which add structure and drying character). Toasted oak adds vanilla. Medium-plus toast adds coconut. Heavy toast and char add caramel, coffee, and smoke. The brewer selects wood type, toast level, and format to achieve a specific flavor target.

Barrel aging adds a second variable: the barrel's previous occupant. A bourbon barrel is saturated with bourbon; the beer extracts both oak character and residual bourbon. A red wine barrel adds tannin and fruit character. A rum barrel adds sweetness and molasses. The pattern is calibrated to the base beer and the target interaction — a delicate Saison in a bourbon barrel will be overwhelmed; a Russian Imperial Stout absorbs the bourbon and integrates it.

Format determines timescale:
- **Chips** — maximum surface area; days to 2 weeks; risk of rapid over-extraction; used for quick oak character
- **Cubes/spirals** — moderate surface area; 2–8 weeks; more controllable than chips; preferred for homebrewing
- **Staves** — commercial format; weeks to months; used in smaller commercial operations
- **Barrels** — minimum surface area relative to volume; months to years; micro-oxygenation through stave pores; the traditional and most complex format

## Properties
- **Wood species** — American oak (stronger vanilla, coconut); French oak (more subtle, spice-forward); Hungarian oak (between American and French); each species produces a distinct flavor profile
- **Toast level** — light (raw wood tannin, little vanilla); medium (vanilla emerging, some toasted grain); medium-plus (strong vanilla, coconut); heavy (caramel, coffee, char); matches to base beer richness
- **Surface area** — chips >> cubes/spirals >> staves >> barrels; higher surface area = faster extraction = less control; lower surface area = slower = more control
- **Micro-oxygenation** — barrels allow slow oxygen ingress through the wood; this oxidizes harsh compounds, promotes ester formation, and advances aging; non-barrel formats must manage oxygen explicitly

## Behavior
```
Given: finished beer (post-primary, post-conditioning) + target wood character
Apply: select format (chips/cubes/spirals/barrel) + toast level + species
       → sanitize wood (boiling water or steam; avoid chemical sanitizers that absorb into wood)
       → add to beer in sealed vessel
       → taste every 3-7 days (chips) or weekly (cubes) or biweekly (barrel)
       → remove or rack off wood when target character is achieved
Yield: beer with integrated wood character at target expression;
       flavors from barrel's previous contents if barrel-aged
```

## Interactions
- **brett-aging** — wood-aging and Brett-aging compose naturally; barrels provide the micro-oxygenation and residual Brett populations that define traditional mixed-fermentation aging
- **fermentation-profile** — wood-aging follows fermentation completion; it is a post-fermentation aging phase, not a fermentation technique
- **measure** — taste is the primary measurement instrument for wood-aging; flavor development cannot be predicted from gravity alone; interval tasting is the feedback mechanism
- **co2-purging** — vessels and all headspace must be CO2-purged during wood aging; micro-oxygenation from barrels is intentional and calibrated; oxygen from atmosphere is not
- **high-gravity-brewing** — high-gravity base beers withstand and integrate wood character better than session beers; wood tannin and vanilla need alcohol and malt richness as backing

## Failure Modes
- **Over-extraction** — the most common failure; harsh tannin, astringency, sawdust character; wood contact time was too long or surface area too high; no technique removes excess tannin from finished beer
- **Not tasting at intervals** — adding cubes and checking at 8 weeks; peak character passed at week 4; over-extracted by the time of assessment
- **Wrong toast for the base beer** — light toast on a Barleywine produces astringent raw wood tannin without the vanilla and coconut integration needed; heavy toast on a delicate Farmhouse overwhelms the base
- **Unsanitized wood** — introducing bacterial contamination with the wood; wild Acetobacter and Lactobacillus on untreated wood produce unintended souring and acetic acid
- **Chemical sanitizer absorption** — soaking wood in Star San or bleach solution; the wood absorbs the sanitizer and releases it into the beer; use boiling water or steam only

## Composes Into
- **bourbon-barrel-stout** — the dominant commercial wood-aging application; Russian Imperial Stout + first-fill bourbon barrel; the pattern defines an entire craft beer category
- **wine-barrel-farmhouse** — Saison or Tripel aged in red or white wine barrel; the wine's residual character interacts with the yeast-derived ester profile
- **blending-program** — commercial wild ale programs use wood aging as one component in a larger blending operation; barrels of different ages are blended for consistency and complexity

## uncode.it Analog
**tap** — Wood-aging is `tap`: it observes and extracts from the wood's contents (vanilla, tannin, previous spirits) without consuming the wood itself, adding those extracted values to the beer stream that passes through. Like `tap(extractWoodCharacter)(beer)` which performs a side-effect extraction on passing beer without terminating the process, wood-aging adds flavor compounds to the beer while the beer continues its development. The wood is not consumed — it is read from, repeatedly, until the reading reaches the target value.
