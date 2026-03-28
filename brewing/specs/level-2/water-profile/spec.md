---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: config
---

# Water Profile — L2 Brewing Primitive

## Primitive
The mineral composition of brewing water specified in ppm for each ion; the environmental constant that historically defined regional beer styles and is actively managed in modern brewing.

## Role
Water profile is the deepest layer of brewing environment specification. The soft water of Pilsen (nearly mineral-free) produces the delicate, clean pilsner that bears the city's name; the hard, sulfate-rich water of Burton-on-Trent produces the crisp, dry bitterness of English pale ales; the carbonate-rich water of Dublin enables the alkaline mash conditions appropriate for heavily roasted stout. These historical associations are not coincidence — they reflect the fact that water mineral composition is the silent constant behind every reaction in every mash and fermentation in a given place. Modern brewers profile their water, profile their target style, and adjust to match.

## Properties
- **Calcium (Ca²⁺)** — 50–150 ppm typical; enzyme activity, yeast health, protein precipitation, water hardness
- **Magnesium (Mg²⁺)** — 10–30 ppm; yeast nutrient at low levels; harsh and bitter at high levels
- **Sodium (Na⁺)** — 0–150 ppm; enhances roundness and fullness at low levels; salty/harsh above 150 ppm
- **Chloride (Cl⁻)** — 0–200 ppm; malt character, roundness, sweetness perception
- **Sulfate (SO₄²⁻)** — 50–400 ppm; hop character, dryness, crispness; the Burton signature
- **Bicarbonate (HCO₃⁻)** — 0–300 ppm; raises mash pH; challenging for pale beers; appropriate for dark malts

## Behavior
```
Given: source water with measured mineral composition; target style with characteristic water profile
Apply: mineral additions (gypsum, calcium chloride, epsom salt, baking soda) or RO dilution
Yield: brewing water at target mineral profile; mash pH and fermentation environment
       appropriate for the intended style
```

## Interactions
- **water** — the substance being profiled
- **pH** — bicarbonate content is the primary driver of mash pH challenge
- **malt** — malt's buffering capacity interacts with water bicarbonate
- **hops** — sulfate:chloride ratio shapes perceived bitterness character

## Failure Modes
- **Excess sulfate** — harsh, metallic dryness; overpowering hop astringency
- **High bicarbonate without dark malts** — alkaline mash pH; poor enzyme performance; harsh extraction
- **Chloramine not removed** — municipal water treatment compound that damages yeast
- **Over-mineralization** — cumulative mineral additions exceed targets; multiple ion imbalances

## Composes Into
- **water-treatment-system** — the brewery system managing water profile
- **water-adjustment** — the technique of modifying minerals to hit target profile
- **recipe** — target water profile is an explicit recipe component

## uncode.it Analog
**config** — Water profile is `config`: it is the configuration applied to the brewing water before any process begins, defining the mineral environment in which all subsequent operations run. Like `config` which sets the environment variables that all downstream processes inherit, the water profile configures Ca²⁺, SO₄²⁻, Cl⁻, and HCO₃⁻ before mashing, and those values propagate through mash chemistry, hop bitterness expression, and fermentation.
