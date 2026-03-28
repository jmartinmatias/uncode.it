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
- **SCOBY microbial diversity** — the SCOBY (Symbiotic Culture of Bacteria and Yeast) is a bacterial cellulose pellicle; the cellulose matrix is produced by Acetobacter xylinum (Komagataeibacter xylinus) and harbors a complex community: acetic acid bacteria (AAB: Acetobacter, Gluconobacter) produce acetic acid and gluconic acid from ethanol; lactic acid bacteria (LAB: Lactobacillus, Leuconostoc) produce lactic acid; yeast (Brettanomyces, Zygosaccharomyces, Torulaspora) ferment sucrose and produce ethanol for the AAB; no two SCOBYs have identical microbial composition; each culture is unique and evolves over time
- **Pellicle formation** — the SCOBY pellicle is not the fermentation culture but its housing; new pellicle forms at the liquid surface each batch as Komagataeibacter produces cellulose during aerobic respiration; the pellicle can be thin (high temperature, short ferment) or thick (long ferment, cool conditions); the pellicle's size does not indicate culture health or kombucha quality; old SCOBY can be discarded after the culture is established in the starter liquid
- **Tea substrate chemistry** — black tea provides caffeine, theophylline, and catechin polyphenols (tannins); these provide nitrogen and growth factors for the microbial community; green tea produces lighter, more delicate kombucha; the tannins chelate metal ions and contribute to the SCOBY's antimicrobial properties; minimum 2–5 g tea per liter is needed for adequate nitrogen
- **Sugar fermentation sequence** — sucrose is hydrolyzed by yeast invertase to glucose and fructose; yeast ferments fructose preferentially, producing ethanol; AAB oxidize ethanol to acetic acid and glucose to gluconic acid; residual sucrose and glucose contribute sweetness; 60–80 g/L sucrose input → approximately 15–20 g/L residual sugars + 0.5–3% ABV + acids in finished kombucha
- **Organic acid profile** — acetic acid (vinegar; dominant; pKa 4.76); gluconic acid (mild, smooth tartness; produced by Gluconobacter from glucose; pKa 3.86); lactic acid (dairy tartness from LAB; less dominant than in kefir or dairy ferments); tartaric acid (from microbial metabolism; trace); glucuronic acid (claimed health benefits; trace); the acetic:gluconic ratio determines whether the kombucha reads as sharp/vinegar vs. smooth/tart
- **Starter liquid ratio** — 10–15% finished kombucha (starter) added to fresh sweet tea at the beginning of each batch; the acidic starter immediately lowers the pH below 4.0, preventing mold and pathogen establishment during the vulnerable early fermentation; without sufficient starter or in compromised conditions, mold (Aspergillus, Penicillium) can establish on the tea surface before the culture acidifies it
- **Second fermentation** — transfer finished kombucha to sealed bottles with flavoring (fruit juice, ginger, herbs); residual sugars or fresh additions feed yeast; CO2 cannot escape; carbonation builds over 2–5 days at room temperature; refrigerate to stop fermentation; over-carbonation (insufficient refrigeration or too much sugar) causes bottle explosion; plastic bottles used as pressure gauges (feel when firm, then refrigerate)
- **pH target** — finished primary kombucha at 2.5–3.5 pH; 3.0–3.5 is the palatable range for most drinkers; below 2.8 is intensely acidic; the acidity is self-protective against contamination and limits further AAB activity by inhibiting their growth at low pH; this self-limiting acidity is the reason mature kombucha is stable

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
