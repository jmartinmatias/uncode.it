---
reviewed: 2026-03-28
level: L5
type: family
uncode_analog: generator
---

# Kombucha — L5 Brewing Primitive

## Primitive
Fermented sweet tea using a SCOBY (symbiotic culture of bacteria and yeast); produces an acidic, lightly effervescent beverage with complex organic acid character from the bacteria-yeast co-fermentation.

## Role
Kombucha is brewing where the SCOBY is the star and the tea is the substrate. The SCOBY — a thick, rubbery mat of bacterial cellulose that harbors multiple yeast and bacterial species — sits in sweet tea and simultaneously ferments: yeast produces alcohol (typically 0.5–3%); acetic acid bacteria (AAB) convert that alcohol to acetic acid; other organic acids (gluconic, lactic, tartaric) accumulate. The result is tangy, slightly sweet, lightly effervescent, with tea character and the specific organic acid profile of the particular SCOBY culture. Flavor in the second fermentation comes from fruit, herbs, or botanicals added after the primary fermentation. The SCOBY is passed between batches as a living culture — the brewers' oldest form of yeast management.

## Properties
- **SCOBY** — symbiotic culture of bacteria (primarily Acetobacter, Gluconobacter) and yeast (Brettanomyces, Zygosaccharomyces)
- **Tea substrate** — black, green, or white tea; provides nitrogen, tannins, and substrate
- **Sugar content** — 60–80 g/L sucrose; fermented to 0.5–3% ABV with the rest converted to acids
- **Organic acid profile** — acetic acid, glucuronic acid, lactic acid, tartaric acid; determines flavor
- **Second fermentation** — sealed bottle with flavoring additions; carbonation develops; 2–5 days
- **pH target** — 2.5–3.5 in finished kombucha; protective against contamination

## Behavior
```
Given: sweetened tea at target concentration; SCOBY with starter liquid
Apply: ferment at 20–25°C for 7–30 days to target pH and flavor
Yield: tangy, lightly alcoholic fermented tea with organic acid character;
       appropriate for second-fermentation carbonation and flavoring
```

## Interactions
- **pH** — target pH of 2.5–3.5; self-protective against contamination once established
- **time** — fermentation time determines acid development and sweetness level
- **temperature** — warmer = faster; summer batches ferment in 7 days; winter may take 3–4 weeks

## Failure Modes
- **Mold contamination** — fuzzy growth on SCOBY; discard entire culture; start fresh
- **Over-fermented** — too long; vinegar-like; unpleasant concentration of acetic acid
- **Under-fermented** — too sweet; not enough acid; vulnerable to contamination
- **Second fermentation explosion** — too much residual sugar; over-pressurized bottle; glass explosion

## Composes Into
- **fermentation-revival** — kombucha is part of the traditional fermented beverage revival

## uncode.it Analog
**generator** — Kombucha is `generator`: each batch is a yielded value from an ongoing sequence that never terminates — the SCOBY is passed forward, starts the next batch, yields a new kombucha, passes forward again. Like a generator function that yields values one at a time while maintaining internal state across yields, the SCOBY maintains its microbial community across batches, yielding finished kombucha from each iteration while persisting its identity indefinitely.
