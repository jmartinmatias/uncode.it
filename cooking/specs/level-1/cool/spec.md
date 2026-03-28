---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: timeout
---

# Cool — L1 Cooking Primitive

## Primitive
Remove heat from an ingredient; halt transformation; change physical state; preserve achieved results.

## Role
Cool is the stop signal of cooking. It halts thermal transformation at the desired point, preventing carryover and loss. It is also generative: cooling changes physical state (setting gels, solidifying fats, firming structures). Proper cooling is not passive — it is an active operation with timing requirements.

## Properties
- **Transformation arrest** — stopping enzymatic activity, protein coagulation, starch gelatinization at the desired point
- **Physical state change** — fat solidifies, gels set, meringues stabilize as temperature drops
- **Carryover management** — food continues to cook internally after removed from heat; cooling accounts for this
- **Rate control** — rapid cooling (ice bath) vs. gradual cooling (resting on counter) produces different outcomes
- **Food safety requirement** — rapid cooling of cooked proteins through the danger zone (4-60°C)

## Behavior
```
Given: an ingredient at elevated temperature after heat application
Apply: removal from heat source, with or without active cooling medium
Yield: ingredient with halted transformation; achieved state preserved;
       temperature stabilized for service or storage
```

## Interactions
- **heat / apply-heat** — cool is the inverse; together they bracket the transformation window
- **rest** — resting is passive cooling; redistribution of juices and temperature equalization
- **gel** — cooling triggers the setting of gels (panna cotta, aspic) from liquid to solid
- **time** — the duration of cooling affects outcome; too-rapid cooling can crack or shrink
- **blanch** — deliberately rapid cooling after brief heat to arrest cooking and preserve color

## Failure Modes
- **Insufficient cooling** — carryover continues transformation past target; overcooked result
- **Too-rapid cooling** — thermal shock; cracked pastry; collapsed soufflé; toughened proteins
- **Cooling in an enclosed space** — steam trapped around food creates unwanted moisture
- **Not cooling before combining** — adding hot components to temperature-sensitive elements (cream, eggs)

## Composes Into
- **blanch** — high heat followed by immediate ice-bath cooling
- **rest** — controlled passive cooling of roasted proteins
- **gel formation** — cooling triggers set state in custards, gelées
- **mise-en-place** — cooled prepped components held for service

## uncode.it Analog
**timeout** — Cool is the timeout primitive: it imposes a hard stop on a running process. Just as timeout terminates an operation that would otherwise run indefinitely, cool terminates thermal transformation at the desired point, preventing it from continuing past the optimal state.
