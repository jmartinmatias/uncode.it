---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: checkpoint
---

# Spunding — L3 Brewing Technique

## Primitive
The technique of sealing the fermentation vessel at a calculated gravity point during active fermentation to capture the CO2 produced by residual yeast activity, naturally carbonating the beer in the same vessel without external CO2 or priming sugar.

## Role
Beer wants to carbonate itself. During active fermentation, yeast produces CO2 continuously. In open or airlock-equipped vessels, this CO2 escapes. Spunding captures it. By sealing the vessel and setting a spunding valve (a pressure relief valve set to a target PSI) at the right gravity point, the brewer traps exactly as much CO2 as the remaining fermentable sugars will produce — carbonating the beer as it finishes fermenting.

The calculation is precise: the brewer needs to know how many gravity points remain when the vessel is sealed, because those points represent the CO2 that will be generated. If the target carbonation is 2.5 volumes and the beer has already dissolved 0.85 volumes from fermentation temperature, the remaining CO2 from residual sugar must produce approximately 1.65 volumes. This translates to a specific gravity point at which to spund.

Spunding is traditional in German lager production, where the technique is called "Speise" in some variants. It is philosophically aligned with the craft of using the beer's own biological activity to complete itself — the same principle as krausening and bottle conditioning, but in the primary vessel. Modern craft brewers increasingly use spunding as a quality technique to minimize exogenous CO2 use and preserve hop aroma by keeping the vessel positive-pressure throughout fermentation.

## Properties
- **Spunding valve** — a pressure relief valve (also called a variable relief valve) set to a target PSI setpoint; opens when internal pressure exceeds the setpoint, venting excess CO2; closes when pressure drops back to setpoint; maintains a constant pressure ceiling in the vessel; available as dial-adjustable (precise) or spring-loaded (less precise but simpler)
- **Seal gravity** — the gravity point at which the vessel is sealed; calculated from: (target CO2 volumes - residual CO2 from fermentation temperature) expressed as gravity points of remaining fermentable sugar; example: targeting 2.5 vol at 18°C (residual 0.85 vol) → need 1.65 vol from remaining sugar → approximately 3.5–4 gravity points; seal at FG + 4 points
- **Target pressure** — PSI corresponding to target CO2 volumes at fermentation temperature; derived from the Henry's Law carbonation chart; sealing too early allows CO2 to build above the spunding valve setpoint and bleed off, wasting carbonation potential
- **Speise** — the traditional German alternative to gravity-based spunding; adding a measured quantity of fresh, unfermented wort (Speise) to the nearly-complete fermentation at sealing; the Speise provides a known fermentable sugar load that produces precisely calculated CO2; used in traditional German lager production where Speise is saved from each brew
- **Transfer pressure** — all transfers from seal point through service must be conducted under CO2 pressure; opening the vessel to atmosphere after sealing loses all accumulated CO2; requires closed transfer equipment (carbonation stone, pressure-transfer fittings, closed-top kegs)
- **Oxygen exclusion benefit** — spunding keeps the vessel under positive CO2 pressure throughout the end of fermentation; atmospheric oxygen cannot enter a pressurized vessel; this is the primary quality advantage over conventional fermentation-then-force-carbonate workflow for hop-sensitive beers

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
**checkpoint** — Spunding is `checkpoint`: it sets a checkpoint at a defined gravity — sealing the fermentor when a specific amount of fermentable sugar remains — and from that point forward, all subsequent CO₂ production is retained rather than vented. Like `checkpoint` which captures the state at a defined moment and preserves it for future use, spunding captures the fermentation at the moment its residual CO₂ potential matches the target carbonation, preserving that state in the sealed vessel.
