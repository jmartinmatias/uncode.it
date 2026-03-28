---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: inject
---

# Dose — L1 Brewing Operation

## Primitive
The precision addition of a reactive ingredient — enzyme, acid, clarifying agent, yeast nutrient, or mineral — at a defined concentration and process point to achieve a specific targeted outcome.

## Role
Not all brewing additions are ingredients in the traditional sense. Grain, hops, and yeast define the beer. Dose is the operation for everything else: the targeted, calculated addition of a reactive substance at a specific quantity and moment. Dose is distinct from bulk ingredient addition because it requires calculation (mg/L, mL/L, or ppm), operates on a known substrate (the current state of the wort or beer), and is guided by a measured current state and a defined target state.

The dose operation covers: enzyme additions (amyloglucosidase, Clarity Ferm, beta-glucanase), direct acid additions (lactic or phosphoric acid to adjust mash or sparge pH), fining agents (gelatin, isinglass, Biofine at specific g/hL rates), yeast nutrients (Fermaid-O, DAP at staggered addition rates), and whirlfloc or Irish moss at defined kettle additions.

What makes dose distinct from the acidify operation (L1) is precision and reactive specificity: acidify is the iterative feedback operation of measuring and adding until a target pH is reached; dose is the calculated single addition of a reactive substance based on known substrate and dosage tables.

## Properties
- **Calculated quantity** — dose is computed from substrate concentration, batch volume, and target outcome; not estimated
- **Process point specificity** — each reactive addition has an optimal addition point; enzyme at pitch, finings post-fermentation, nutrients at 24/48/72-hour marks
- **Substrate dependence** — the dose calculation depends on knowing the current state of the substrate (OG for pitch-rate enzymes, current pH for acid additions, turbidity for fining doses)
- **Reactivity window** — reactive additions have active windows; enzyme continues until heat-inactivated; finings settle over 24–72 hours; nutrients are consumed within hours
- **Single-direction** — dose is a one-way addition; there is no undose operation; overdosing is not correctable for most reactive additions

## Behavior
```
Given: wort or beer at defined state; target outcome (specific pH, FG, clarity, yeast health)
       + reactive ingredient with known dose rate
Apply: calculate required quantity from substrate volume and dose rate
       → add at defined process point → allow reaction time
Yield: substrate modified toward target; reactive addition consumed or inactivated
```

## Interactions
- **enzyme** — exogenous enzyme additions are dosed at calculated rates based on wort volume and target attenuation
- **acidify** — acidify is iterative (measure-add-measure); dose is calculated (compute-add); for direct acid additions where pH response is predictable from known acid concentration, dose is used
- **measure** — dose calculation requires measuring the current state of the substrate before calculating the required quantity
- **fining** — fining agents (gelatin, isinglass, Biofine) are dosed at manufacturer-specified rates per volume

## Failure Modes
- **Under-calculation** — incorrect substrate volume or concentration estimate; dose insufficient for target outcome; enzyme under-attenuates, finings under-clarify
- **Missed process window** — enzyme added too late (post-packaging); finings added too warm; nutrients added too late for yeast to use them
- **Accumulation without tracking** — multiple dose additions without tracking; cumulative concentration exceeds target; over-sulfated water from multiple mineral additions
- **Trusting dosage tables without substrate verification** — applying standard dose rate to an atypical substrate; beta-glucan content of specific oat lots varies; standard dose insufficient

## Composes Into
- **exogenous-enzyme** — enzyme addition is the primary dose application for fermentability modification
- **fining** — fining technique uses dose as its addition mechanism
- **water-adjustment** — mineral additions to water are calculated dose operations
- **yeast-management** — yeast nutrient additions are dosed at staggered points through fermentation

## uncode.it Analog
**inject** — Dose is `inject`: it injects a precisely calculated dependency — an enzyme, acid, or agent — into the process at the point where that dependency is needed. Like dependency injection which supplies a component's required resources at the moment of use rather than building them in, dose supplies the reactive ingredient at the specific process point where its reactivity is needed, at the quantity the substrate requires.
