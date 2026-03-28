---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: inspect
---

# Malt Bill Analysis — L2 Brewing Structure

## Primitive
The computed analytical view of a grain bill: fermentable vs. unfermentable sugar fraction, color contribution by component, protein contribution by component, diastatic power surplus or deficit, and the implications of each for fermentation behavior and finished beer character.

## Role
The grain bill is the input — the list of malts and their weights. The malt bill analysis is the computation over that input — what the grain bill actually implies for the beer's fermentable content, color, protein, and enzyme activity. The two are different structures: one is a recipe ingredient list; the other is the analytical consequence of that list.

A brewer who reads a grain bill knows what went in. A brewer who reads a malt bill analysis knows what will come out. The analysis answers: Will this grain bill have enough diastatic power to convert all the adjuncts? Will the protein contribution support foam without causing chill haze? Is the fermentable fraction high enough for the target FG, or will this beer finish sweeter than expected? Will 20% oats create a lipid burden that undermines foam? These questions cannot be answered by reading the grain bill alone — they require computing the analysis.

The malt bill analysis is the structure that a recipe management system builds automatically from a grain bill input, and that a brewer builds manually when designing a recipe from scratch. It makes latent implications of the grain bill explicit before brew day, when they can still be corrected.

## Properties
- **Fermentable fraction** — percentage of total grain bill extract that is fermentable by brewing yeast; determined by malt type (base malt ≈ 75–80% fermentable; crystal malt ≈ 0% fermentable; roasted malt ≈ 0% fermentable); determines predicted final gravity at a given attenuation
- **Unfermentable fraction** — dextrins, caramelized sugars, and complex carbohydrates that remain in finished beer; contributes body, sweetness, and mouthfeel; high unfermentable fraction → full-bodied, sweet; low → thin, dry
- **Color contribution by component** — each grain's SRM increment at its bill percentage; aggregates to predicted total SRM; identifies which grains dominate color and which are color-neutral
- **Protein analysis** — total protein %, high-molecular-weight protein fraction (haze risk), low-molecular-weight protein fraction (foam contribution, yeast nutrition via FAN); modified from grain protein by mash temperature and protein rest; high-adjunct bills (wheat, oats) change the protein fraction substantially
- **Diastatic power surplus/deficit** — total diastatic power (°Lintner) of the enzyme-active grain bill divided by total grain bill weight; must exceed the conversion requirement for all starchy adjuncts; base malt alone ≈ 120–150 °L; adjuncts contribute 0; blends with >30% unenzymatic adjuncts risk insufficient diastatic power without high-DP base malt
- **Lipid contribution** — oats, flaked corn, and flaked wheat contribute lipids that are foam-negative; high-oat grain bills (>20%) require assessment of lipid burden vs. protein contribution

## Behavior
```
Given: grain bill with each component's weight, color (°L/EBC), protein %, and diastatic power
Apply: calculate fermentable fraction by malt type
       → sum color contributions (Morey formula)
       → estimate protein fractions from malt specifications
       → sum diastatic power; verify against adjunct load
       → identify lipid contributors and assess foam impact
Yield: malt bill analysis with predicted fermentable fraction, color, protein profile,
       diastatic power surplus, and foam risk assessment
```

## Interactions
- **grain-bill** — the grain bill is the input; malt bill analysis is the computation over it; they describe the same recipe from different perspectives
- **malt** — each malt's specification (color, protein, DP, fermentability) is the raw data for the analysis
- **efficiency** — actual brewhouse efficiency scales the extract yield from the analysis; predicted OG from analysis is calibrated by efficiency
- **foam-profile** — malt bill analysis produces the protein and lipid data that inform the foam profile's stability assessment
- **attenuation** — the fermentable fraction from the malt bill analysis is the primary input to attenuation and predicted FG calculation
- **recipe** — the malt bill analysis is the analytical layer between the recipe's grain bill and the brewer's predicted outcomes

## Failure Modes
- **Assuming all adjuncts are enzyme-neutral** — high-adjunct bills (40% flaked corn) can exceed the base malt's diastatic power; conversion is incomplete; low OG, starchy haze
- **Ignoring protein fraction in oat-heavy bills** — high oat % increases both foam-positive proteins AND lipids; the net foam impact depends on which dominates, and that depends on oat variety and processing
- **Color without hue** — summing SRM contributions but not noting which components dominate; misses hue character differences that produce the same SRM with different visual results
- **FAN assumption** — base malt at normal DP provides adequate FAN; adjunct-heavy bills dilute FAN below yeast nutrition threshold without supplementation

## Composes Into
- **recipe** — malt bill analysis is a computed layer of the recipe structure; recipe management systems generate it automatically from the grain bill
- **efficiency** — predicted extract yield from the malt bill analysis is normalized by actual brewhouse efficiency
- **foam-profile** — protein and lipid data from the analysis informs the foam stability specification
- **attenuation** — fermentable fraction from the analysis drives the FG prediction

## uncode.it Analog
**inspect** — Malt bill analysis is `inspect`: it provides a deep runtime view of the object's internal state — all properties, their types, and their current values — that is not visible from the object's interface alone. Like `inspect` in a REPL or debugger which reveals the internal structure of a value beyond its surface representation, the malt bill analysis reveals the internal implications of the grain bill that are not visible from reading the ingredient list. The grain bill is the interface; the malt bill analysis is the inspect output.
