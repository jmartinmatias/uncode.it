---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: memoize
---

# Spunding — L3 Brewing Technique

## Primitive
The technique of sealing the fermentation vessel at a calculated gravity point during active fermentation to capture the CO2 produced by residual yeast activity, naturally carbonating the beer in the same vessel without external CO2 or priming sugar.

## Role
Beer wants to carbonate itself. During active fermentation, yeast produces CO2 continuously. In open or airlock-equipped vessels, this CO2 escapes. Spunding captures it. By sealing the vessel and setting a spunding valve (a pressure relief valve set to a target PSI) at the right gravity point, the brewer traps exactly as much CO2 as the remaining fermentable sugars will produce — carbonating the beer as it finishes fermenting.

The calculation is precise: the brewer needs to know how many gravity points remain when the vessel is sealed, because those points represent the CO2 that will be generated. If the target carbonation is 2.5 volumes and the beer has already dissolved 0.85 volumes from fermentation temperature, the remaining CO2 from residual sugar must produce approximately 1.65 volumes. This translates to a specific gravity point at which to spund.

Spunding is traditional in German lager production, where the technique is called "Speise" in some variants. It is philosophically aligned with the craft of using the beer's own biological activity to complete itself — the same principle as krausening and bottle conditioning, but in the primary vessel. Modern craft brewers increasingly use spunding as a quality technique to minimize exogenous CO2 use and preserve hop aroma by keeping the vessel positive-pressure throughout fermentation.

## Properties
- **Spunding valve** — pressure relief valve set to target PSI; opens when internal pressure exceeds setpoint; maintains constant pressure ceiling
- **Seal gravity** — the gravity point at which the vessel is sealed; must be calculated from target CO2, fermentation temperature (residual CO2), and remaining fermentables
- **Target pressure** — PSI corresponding to target CO2 volumes at fermentation temperature; use carbonation chart
- **Transfer pressure** — beer transferred under pressure to serving vessel; maintaining CO2 from seal through service avoids oxygen pickup and preserves carbonation

## Behavior
```
Given: active fermentation with known OG, known target FG, target CO2 volumes
Apply: calculate seal_gravity = FG + gravity_points_needed_for_target_CO2
       → when gravity reaches seal_gravity: seal vessel, set spunding valve to target PSI
       → fermentation continues, pressure builds to spunding valve setpoint
       → valve opens to bleed excess; holds at target PSI as fermentation completes
Yield: fully fermented beer at target carbonation, achieved without external CO2
       → transfer under pressure to serving vessel; maintain CO2 throughout
```

## Interactions
- **carbonate** — spunding is an alternative implementation of the `carbonate` L1 operation; instead of adding CO2 externally, it captures endogenous CO2
- **carbonation-profile** — the target CO2 volumes from the carbonation-profile drive the spunding calculation
- **fermentation-profile** — the seal gravity is a calculated trigger point within the fermentation-profile's attenuation stage
- **measure** — gravity must be measured accurately to hit the seal point; early sealing over-carbonates; late sealing under-carbonates
- **transfer** — the entire system must be kept under pressure from seal through service; pressure-transfer equipment is required

## Failure Modes
- **Sealing too early** — too many gravity points remaining; excess CO2 over-pressurizes the vessel; spunding valve bleeds off CO2 that should be in the beer; result: under-carbonated if valve was too low, or vessel rupture risk if valve was absent
- **Sealing too late** — fermentation nearly complete; insufficient CO2 remaining; under-carbonated beer; requires supplemental CO2 anyway
- **No spunding valve** — sealing a vessel with active fermentation and no pressure relief; CO2 builds without bound; vessel failure; safety hazard
- **Pressure transfer not maintained** — opening the vessel to atmospheric pressure after sealing; CO2 escapes; all carbonation work lost
- **Temperature calculation error** — residual CO2 is temperature-dependent; using the wrong fermentation temperature in the calculation produces systematic carbonation error

## Composes Into
- **lager-process** — spunding is the traditional carbonation technique for German lagers; the technique's precision is aligned with lager production standards
- **hop-aroma-preservation** — positive vessel pressure throughout fermentation and transfer prevents oxygen ingress and preserves hop volatiles; particularly valuable for hop-forward styles
- **closed-system-brewing** — spunding is a component of fully closed brewing, where beer never contacts atmosphere from pitch to glass

## uncode.it Analog
**memoize** — Spunding is `memoize` applied to CO2 production: instead of allowing the CO2 produced during fermentation to escape (and then paying the cost again by adding external CO2), it captures and stores the CO2 at the point of production for later use. Like `memoize` which saves computed results so they don't need to be recomputed, spunding saves the CO2 that fermentation produces so it doesn't need to be re-purchased and re-introduced. The savings are real: the yeast already did the work; spunding simply retains the output.
