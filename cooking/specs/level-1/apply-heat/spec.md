---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Apply-Heat — L1 Cooking Primitive

## Primitive
Expose an ingredient to thermal energy from any source, with specified intensity and duration, to produce a controlled transformation.

## Role
Apply-heat is the operation that activates the heat atom. It is the controlled, deliberate act of putting an ingredient in contact with or proximity to a heat source. Every cooking technique that uses heat is an instance of apply-heat with specific parameters: source, intensity, duration, and method of contact.

## Properties
- **Source specification** — which heat delivery method (conduction, convection, radiation, induction)
- **Intensity control** — how much energy per unit time; flame height, oven temperature, burner setting
- **Duration control** — how long the ingredient is exposed; directly produces the degree of transformation
- **Contact method** — direct (pan contact), indirect (oven air), submersion (liquid), steam
- **Monitoring requirement** — apply-heat is an active operation; leaving it unsupervised risks loss

## Behavior
```
Given: an ingredient at starting temperature, a heat source, an intensity level
Apply: thermal energy for a specified duration using the specified delivery method
Yield: ingredient transformed according to the temperature and time parameters;
       browning if dry-heat above 140°C; gentle cooking if moist-heat below 100°C
```

## Interactions
- **heat** — the L0 atom; apply-heat is the operation that delivers it
- **cool** — the inverse operation; stops the heat application
- **fat** — mediates heat transfer between source and ingredient in pan cooking
- **time** — duration of application; combined with intensity determines total energy input
- **temperature** — the quantity that results from apply-heat; monitored to hit targets

## Failure Modes
- **Wrong intensity** — too high burns exterior; too low fails to produce transformation
- **Unmonitored application** — leaving heat unattended without timers or sensory monitoring
- **Thermal shock** — cold ingredient into very hot pan; temperature crash; uneven cooking
- **Not preheating** — adding food before the cooking surface or oven reaches target temperature

## Composes Into
- **sauté** — high-heat pan with fat, short duration
- **roast** — oven convection heat, long duration
- **all heat-based techniques** — every technique is apply-heat with specific parameters

## uncode.it Analog
**apply** — Apply-heat is directly the apply primitive: it takes a transformation function (the heat-induced reaction) and applies it to an ingredient, producing a new state. The technique specifies which function; apply-heat executes it.
