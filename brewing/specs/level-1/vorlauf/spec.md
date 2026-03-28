---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: prime
---

# Vorlauf — L1 Brewing Primitive

## Primitive
The recirculation of the first cloudy wort runnings back through the grain bed to clarify the liquid before it is sent to the kettle; the filter-establishment step between mash and lauter.

## Role
The grain bed is not immediately ready to act as a filter. The first wort drawn from the mash is turbid — it carries grain particles, husks, and unconverted starch that were disturbed when the mash tun was opened. Sending this directly to the kettle introduces material that produces astringency, haze, and off-flavors in the finished beer. Vorlauf solves this by recirculating — drawing wort from the bottom of the mash tun and returning it gently to the top — until the grain bed settles and the wort runs clear.

Vorlauf is not cleaning the wort. It is establishing the grain bed's structure as a living filter. Once the bed is set, it does the clarification work for the entire lauter. Without vorlauf, the grain bed never establishes and the lauter produces cloudy, particle-laden wort throughout.

The name comes from German brewing: "Vorlauf" means "pre-run." In traditional German lager breweries, it is a formal step with a defined volume and clarity threshold. In homebrewing, it is often done informally until the wort "runs clear" — which is the correct empirical criterion regardless of the formality of the procedure.

## Properties
- **Volume** — typically 1–2 quarts (1–2 liters) recirculated before clarity is achieved; wheat-heavy grain bills require more vorlauf (wheat husks are absent, grain bed compacts poorly and takes longer to set); rye malt grain bills may require 3–5 quarts due to beta-glucan slime
- **Flow rate** — must be slow and gentle (typically 0.25–0.5 quarts per minute); aggressive pumping creates a pressure differential through the grain bed that disturbs rather than settles it; slow flow allows the bed to self-organize
- **Return position** — wort returned to the top of the mash must land gently, not disturb the surface; a vorlauf arm, manifold, or grant distributes the returning wort without creating craters or channels in the grain bed surface
- **Clarity criterion** — wort is ready when it runs without visible grain particles; "clear" does not mean optically transparent (wort is naturally turbid from dissolved proteins and sugars); particle-free is the correct criterion; hold a sample to light and check for suspended particles
- **RIMS/HERMS continuous recirculation** — recirculating mash systems (RIMS: recirculating infusion mash system; HERMS: heat exchanger recirculating mash system) perform continuous vorlauf throughout the entire mash; this produces cleaner wort throughout the lauter and allows precise temperature step control; the grain bed is never disturbed because flow rate is controlled by a pump with a throttle valve
- **Stuck vorlauf** — fine crush, high wheat percentage, or beta-glucan-rich grain (oats, rye, unmodified barley) can compact the grain bed so tightly that flow stops; fix by gently stirring the top 1–2 inches of the grain bed with a spoon, allowing the bed to resettle, and reducing flow rate before resuming recirculation

## Behavior
```
Given: mash complete, grain bed settled, mash tun valve opened
Apply: draw wort slowly from bottom → return gently to top of grain bed
       → repeat until wort runs particle-free (typically 5–15 minutes)
Yield: established grain bed acting as a continuous filter
       → subsequent lauter produces clarified wort throughout the run
```

## Interactions
- **mash** — vorlauf begins when mash is complete; it cannot begin until the grain bed has had time to settle
- **lauter** — vorlauf establishes the grain bed that lauter depends on; the two operations are sequential and the second presupposes the first
- **sparge** — the clarity established by vorlauf carries through the sparge; a disrupted bed during sparging undoes vorlauf's work
- **temperature** — wort should remain at or above mash-out temperature during vorlauf to prevent starch re-gelatinization in the grain bed

## Failure Modes
- **Skipping vorlauf** — first runnings carry grain particles into the boil; astringency, haze, and off-flavors result
- **Flow too fast** — disturbs the grain bed instead of settling it; vortex and channeling prevent bed formation; wort never clears
- **Turbulent return** — wort returned aggressively to the top of the grain breaks the bed surface; undoes the recirculation's work
- **Over-vorlauf** — recirculating so much wort at high temperature can over-extract tannins from the husks; stop when clear, not when "extra clear"
- **Stuck bed during vorlauf** — fine crush or wheat-heavy grist can compact; requires stirring and re-setting the bed before lauter

## Composes Into
- **lauter** — vorlauf is the precondition operation for a successful lauter
- **wort-clarity** — the intermediate quality state between mash and boil
- **process-consistency** — consistent vorlauf procedure produces consistent wort clarity batch to batch

## uncode.it Analog
**prime** — Vorlauf is `prime`: it primes the grain bed filter before the actual lauter begins — running cloudy wort back over the grain until the bed self-organizes into a working filter. Like `prime` which initializes a system into a ready state before the main operation begins, vorlauf initializes the grain bed from a loose, leaking state into a functioning clarification medium.
