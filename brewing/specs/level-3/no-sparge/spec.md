---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: simplify
---

# No-Sparge — L3 Brewing Primitive

## Primitive
Use a single large mash volume without a separate sparging step; deliberately sacrificing efficiency for process simplicity and a characteristic fuller, richer malt expression.

## Role
No-sparge is the deliberate omission of sparging. Instead of mashing with a typical 2.5–3 L/kg ratio and then sparging to collect remaining sugars, the brewer uses enough water upfront to achieve the full pre-boil volume in a single mash. This means more grain is required (15–20% more) to achieve the same OG, but the resulting wort has a different character: it is richer, rounder, more malt-forward because it has not been diluted by sparge water and has a higher concentration of desirable wort compounds. No-sparge brewing is simpler in execution and produces a distinct flavor benefit that justifies the extra grain cost for styles where full malt character is the goal.

## Properties
- **Single volume** — all mash water added upfront; no sparge water addition
- **Efficiency trade-off** — typically 60–70% efficiency vs. 75–80% with sparge; requires more grain
- **Flavor benefit** — richer, rounder, fuller malt character; no tannin risk from over-sparging
- **Process simplification** — removes the sparge step; faster and simpler brewday
- **First runnings concentration** — wort never diluted; higher concentration of desirable compounds

## Behavior
```
Given: recipe with known target OG; mash volume calculated for single-addition collection
Apply: mash with full pre-boil volume; drain directly without sparge
Yield: lower efficiency but richer wort with fuller malt character;
       no tannin risk; simpler process
```

## Interactions
- **sparge** — this technique is defined by the deliberate omission of sparge
- **water** — mash volume calculated to achieve full pre-boil volume in one addition
- **malt** — requires more malt to compensate for efficiency loss
- **lauter** — single drain collection; grain bed rinse omitted

## Failure Modes
- **Insufficient grain** — efficiency lower than expected; target OG not reached; must add DME
- **Thick mash** — single large volume makes mash thinner, but dough balls possible if poorly mixed
- **Lost efficiency savings** — using premium malt for a recipe designed for high efficiency; cost increases

## Composes Into
- **recipe** — no-sparge requires recipe adjustment for efficiency
- **process-consistency** — simpler process means fewer variables and more consistent batches

## uncode.it Analog
**simplify** — No-sparge is the `simplify` primitive: it removes a process step deliberately, accepting a trade-off (efficiency) in exchange for less complexity and a different (arguably better) output character. Like simplification in code that removes indirection in exchange for directness, no-sparge removes the sparge step and produces a more direct, concentrated malt expression.
