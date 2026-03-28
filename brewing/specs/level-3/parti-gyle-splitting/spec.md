---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: slice
---

# Parti-Gyle Splitting — L3 Brewing Technique

## Primitive
The physical technique of collecting wort runnings into separate vessels by sequence or gravity cut, producing two or more worts of different strength from a single grain bill; the operation that makes parti-gyle production possible.

## Role
Parti-gyle splitting is not a recipe strategy — it is a physical technique. The parti-gyle pattern (L4) describes the production logic; splitting is the specific operation of separating the runnings. Understanding the technique independently of the pattern matters because splitting decisions — where to cut, how much to blend back, which fractions go to which product — are technical choices with precise physical consequences.

First runnings from the lauter tun carry the highest concentration of extract. As sparging continues, the concentration of sugars in the wort decreases as the grain bed is diluted. This concentration gradient is the physical basis of parti-gyle splitting: the first fraction, collected before sparging begins or during early sparging, will be significantly higher in gravity than later fractions. At the extreme, collecting only first runnings (no sparge, or no-sparge brewing) produces a concentrated wort suitable for a high-gravity beer; the subsequent sparging runnings are collected separately for a low-gravity product.

The cut point is a technical decision: collect the first X% of anticipated volume as the primary wort, then collect the balance. The gravity at the cut point is measured by the brewer and determines the strength of each fraction. Blending — mixing some second runnings back into the first fraction, or combining fractions in calculated proportions — allows the brewer to hit precise gravity targets for each product from a single grain bill.

## Properties
- **First runnings** — initial wort collected from the lauter tun, pre-sparge or early sparge; highest gravity, highest color, highest hop-utilization compounds; typical OG 1.080–1.120 from a standard grain bill
- **Second runnings** — later wort collected as sparging continues; progressively lower gravity; typical OG 1.020–1.040 from a standard grain bill that yielded 1.080 first runnings
- **Cut point** — the volume or gravity reading at which the brewer switches collection from primary to secondary vessel; determines the gravity of each fraction
- **Gravity measurement at cut** — the brewer must measure specific gravity (refractometer or hydrometer) of the running wort to determine when to cut and what gravity each fraction will achieve at target volume
- **Blending calculation** — if the split fractions do not hit gravity targets independently, the brewer blends measured volumes of each fraction; the blending calculation uses the mixing equation: (V1 × G1 + V2 × G2) / (V1 + V2) = target G
- **Efficiency tradeoff** — parti-gyle splitting extracts maximum value from the grain bill at the cost of efficiency per product; the combined gravity of all fractions equals the single-batch extract

## Behavior
```
Given: grain bill designed for parti-gyle production; two separate collection vessels
Apply: begin runoff collection into primary vessel (strong wort)
       → measure running gravity; at cut point, switch collection to secondary vessel
       → continue sparging; collect second runnings separately
       → measure each fraction; blend if necessary to hit gravity targets
Yield: two distinct wort fractions at defined gravity targets;
       each ready for separate hop addition, boil, and fermentation
```

## Interactions
- **lauter** — the lauter operation produces the gravity gradient that makes splitting possible; sparge rate and volume are coordinated with the splitting operation
- **sparge** — sparge water volume determines how far the gravity drops in second runnings; less sparge water produces higher-gravity second runnings
- **gravity** — the primary measurement used to determine cut point and validate fraction targets
- **parti-gyle** — the L4 pattern that describes the production strategy; parti-gyle-splitting is the technique that implements it

## Failure Modes
- **Missing the cut point** — not monitoring running gravity; switching too early (wastes strong wort into the second fraction) or too late (dilutes first fraction with weak wort)
- **Astringent second runnings** — sparging past 1.008–1.010 SG extracts tannins from grain husks at high sparge water temperature; second runnings can be astringent if sparging is carried too far
- **Gravity miscalculation** — not accounting for the volume at which each fraction is collected; predicting OG without measuring and calculating the actual dilution
- **Equipment limitation** — requires two vessels capable of holding wort simultaneously during lautering; most homebrewing setups have a single kettle, requiring improvisation

## Composes Into
- **parti-gyle** — the L4 pattern for two-beer production from one grain bill; parti-gyle-splitting is the implementation technique
- **efficiency** — the total extract from a parti-gyle split equals the single-batch efficiency; the split does not change total extract, only its distribution

## uncode.it Analog
**slice** — Parti-gyle splitting is `slice`: it takes a continuous sequence (the wort runnings) and divides it at a specified index or condition into two or more sub-sequences, each representing a different portion of the original. Like `slice` which extracts a subsequence from an array at defined start and end positions, parti-gyle splitting extracts a high-gravity subsequence (first runnings) and a low-gravity subsequence (second runnings) from the continuous stream of lauter output.
