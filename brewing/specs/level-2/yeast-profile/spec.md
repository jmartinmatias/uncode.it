---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: type
---

# Yeast Profile — L2 Brewing Primitive

## Primitive
The characterization of a yeast strain's fermentation behavior: attenuation range, temperature range, flocculation, and flavor compound production; an invariant set of strain-specific properties.

## Role
The yeast profile is the specification sheet of a yeast strain — its characteristic behaviors that cannot be significantly changed by the brewer. A highly attenuative strain like WLP001 California Ale finishes dry at 73–80%; a lower-attenuating English strain like Wyeast 1098 finishes at 73–78% but with characteristic ester character; a Belgian Saison strain ferments extremely dry and produces fruity, spicy phenolics. The brewer selects a strain for its profile; they can push the strain's behavior at the margins (temperature adjustments alter ester production) but the strain's fundamental character is constant. The yeast profile is the fixed parameter within which the brewer works.

## Properties
- **Attenuation range** — percentage of sugars consumed; determines dryness and body
- **Temperature range** — optimal fermentation temperature range; defines style possibilities
- **Flocculation** — tendency to clump and settle; high (clear beer), medium, low (hazy, requires fining)
- **Ester production** — fruity flavor compounds; increases with temperature; strain-dependent baseline
- **Phenolic production** — spicy, clove-like compounds; present in hefeweizen and Belgian strains; absent in clean strains
- **Alcohol tolerance** — maximum ABV before yeast stress and death; important for high-gravity beers

## Behavior
```
Given: defined wort composition and fermentation conditions within strain's tolerance
Apply: fermentation with this strain
Yield: beer with flavor characteristics specific to the strain —
       attenuation, ester and phenol levels, and fermentation speed
       within the strain's documented profile range
```

## Interactions
- **yeast** — the yeast organism whose behavior the profile describes
- **temperature** — within the strain's range, temperature adjustments modulate ester production
- **ferment** — yeast profile determines the character of fermentation
- **attenuation** — the primary output metric described by yeast profile

## Failure Modes
- **Wrong strain for style** — Belgian saison yeast in an American lager recipe; fundamental character mismatch
- **Strain beyond alcohol tolerance** — high-gravity beer fermented with low-tolerance strain; stuck fermentation
- **Temperature outside range** — phenolic off-flavors from heat stress; sulfur from cold stress
- **Old or mixed culture** — degraded strain behavior; unexpected attenuation or off-flavors

## Composes Into
- **recipe** — yeast profile selection is a core recipe decision
- **attenuation-target** — profile constrains achievable attenuation range
- **yeast-bank** — bank stores profiles as living cultures

## uncode.it Analog
**type** — Yeast profile is `type`: it defines the type of fermentation organism — what it can and cannot do, what it will produce under given conditions, what temperature range it occupies. Like a `type` definition that specifies the interface and behavior of a value, the yeast profile specifies the strain's attenuation range, ester character, flocculation, temperature tolerance, and alcohol limits before a single cell is pitched. Every fermentation operation runs on a specific yeast type.
