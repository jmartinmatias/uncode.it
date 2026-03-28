---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: debug
---

# Off-Flavor Diagnosis — L4 Brewing Primitive

## Primitive
Identifying specific flavor defects in finished beer and tracing them to their process cause through sensory analysis and systematic reasoning; the quality control feedback loop that converts failures into learning.

## Role
Off-flavor diagnosis is brewing's debugging practice. When a beer tastes wrong, the brewer must work backward from the sensory signal to the process failure that caused it. The sensory vocabulary is precise: diacetyl tastes like butter (insufficient conditioning or yeast reabsorption); DMS tastes like creamed corn (insufficient boil or too-slow chilling); acetaldehyde tastes like green apples (incomplete fermentation); isovaleric acid tastes like cheese (old hops); hydrogen sulfide smells like rotten eggs (yeast stress). Each off-flavor is a specific molecule with a specific cause that can be traced to a specific process failure. The diagnosis pattern is: identify the compound, identify its origin, trace the process failure, correct it, verify in the next batch.

## Properties
- **Diacetyl** — buttery, slick; cause: insufficient diacetyl rest or time at low temperature; correction: diacetyl rest before cold crash
- **DMS (dimethyl sulfide)** — creamed corn; cause: slow wort chilling or under-boil; correction: vigorous boil + rapid chill
- **Acetaldehyde** — green apple; cause: incomplete fermentation; correction: extend conditioning time
- **Isovaleric acid** — cheese, rancid; cause: old hops, stressed yeast; correction: fresh hops, healthy pitch
- **Phenolic/medicinal** — plastic, Band-Aid; cause: wild yeast contamination, chlorine in water; correction: campden tablet, sanitation
- **Acetic acid** — vinegar; cause: acetobacter contamination via oxygen exposure; correction: exclude oxygen during transfers

## Behavior
```
Given: off-flavor detected in finished beer; sensory description of the fault
Apply: match sensory description to known compound; trace compound to its production pathway
Yield: identified process failure; corrective action for next batch;
       batch-to-batch improvement from systematic feedback
```

## Interactions
- **process-consistency** — off-flavor diagnosis is the feedback mechanism for process consistency
- **quality-control** — off-flavor detection is a core quality control function
- **ferment** — many off-flavors originate in fermentation; diagnosis points back there

## Failure Modes
- **Confounded diagnosis** — multiple off-flavors present; hard to isolate individual causes
- **Palate fatigue** — taster too familiar with their own off-notes; cannot perceive them anymore
- **Wrong assignment** — blaming fermentation for a mash problem or vice versa; wrong correction applied
- **No process change** — diagnosis correct but correction not implemented; same failure repeats

## Composes Into
- **quality-control** — off-flavor diagnosis is the core quality feedback loop
- **process-consistency** — diagnosis results drive process corrections

## uncode.it Analog
**debug** — Off-flavor diagnosis is the `debug` primitive: systematic identification of unexpected outputs, tracing them to their origin in the process, and implementing corrections. Like `debug` which locates the source of incorrect behavior through observation, hypothesis, and verification, off-flavor diagnosis locates the source of flavor defects through sensory observation and process tracing.
