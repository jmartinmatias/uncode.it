---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: state
---

# Wort — L2 Brewing Primitive

## Primitive
The sweet, unfermented liquid extracted from malted grain; the intermediate form produced by mashing and lautering that awaits fermentation.

## Role
Wort is brewing's most important intermediate structure. It is not beer — beer requires fermentation. But it is not grain either — it has been fundamentally transformed by enzymes. Wort is a complex aqueous solution of fermentable sugars (primarily maltose), dextrins, proteins, amino acids, minerals, and hop compounds. Its composition at this stage determines everything about the fermentation to come: the gravity sets the upper bound of alcohol; the sugar composition determines how dry or sweet the beer will finish; the amino acid content (free amino nitrogen) affects yeast nutrition and growth; the hop compounds in the wort will determine bitterness and aroma.

## Properties
- **Specific gravity** — measure of dissolved sugar density; OG of the recipe
- **Sugar composition** — primarily maltose (70%), glucose (10%), fructose (2%), maltotriose (15%), dextrins (unfermentable)
- **Free amino nitrogen (FAN)** — yeast-assimilable nitrogen; critical for yeast nutrition; low FAN causes fermentation problems
- **Color** — SRM value established by wort; darker from roasted malts, lighter from pale malts
- **Hop compounds** — isomerized alpha acids (bitterness); aromatic oils (reduced by boil but present)
- **Hot break** — protein-polyphenol coagulate; should be minimized in clear wort but not eliminated entirely

## Behavior
```
Given: milled grain + hot water mash at defined temperature and pH
Apply: mash conversion, lautering, boiling
Yield: sweet, sterile liquid with defined gravity, color, hop character,
       and yeast nutrient profile — ready for fermentation
```

## Interactions
- **malt** — the source material; wort composition reflects grain bill decisions
- **water** — wort is water with dissolved grain compounds
- **yeast** — wort is the substrate yeast transforms; its composition determines fermentation character
- **mash** — the operation that creates wort from grain and water

## Failure Modes
- **Under-converted wort** — starch not fully converted; hazy wort; low gravity; fermentation issues
- **Infected wort** — contaminated before pitching; competing organisms have head start over pitched yeast
- **Poor hot break** — excessive protein in wort; haze, foam negative compounds in finished beer
- **Wrong gravity** — mash efficiency failure; recipe intent not achieved

## Composes Into
- **ferment** — wort is the input to fermentation; fermented wort becomes beer
- **recipe** — target wort parameters are core recipe specifications

## uncode.it Analog
**state** — Wort is the `state` primitive: an intermediate form that captures the accumulated result of upstream operations and holds it pending the next transformation. Like `state` which represents the system's condition at a point in time, wort is the momentary form of brewing — no longer grain, not yet beer, fully defined by what came before it and determinative of what comes after.
