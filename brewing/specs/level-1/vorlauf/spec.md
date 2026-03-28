---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Vorlauf — L1 Brewing Primitive

## Primitive
The recirculation of the first cloudy wort runnings back through the grain bed to clarify the liquid before it is sent to the kettle; the filter-establishment step between mash and lauter.

## Role
The grain bed is not immediately ready to act as a filter. The first wort drawn from the mash is turbid — it carries grain particles, husks, and unconverted starch that were disturbed when the mash tun was opened. Sending this directly to the kettle introduces material that produces astringency, haze, and off-flavors in the finished beer. Vorlauf solves this by recirculating — drawing wort from the bottom of the mash tun and returning it gently to the top — until the grain bed settles and the wort runs clear.

Vorlauf is not cleaning the wort. It is establishing the grain bed's structure as a living filter. Once the bed is set, it does the clarification work for the entire lauter. Without vorlauf, the grain bed never establishes and the lauter produces cloudy, particle-laden wort throughout.

The name comes from German brewing: "Vorlauf" means "pre-run." In traditional German lager breweries, it is a formal step with a defined volume and clarity threshold. In homebrewing, it is often done informally until the wort "runs clear" — which is the correct empirical criterion regardless of the formality of the procedure.

## Properties
- **Volume** — typically 1–2 quarts recirculated before clarity is achieved; varies with grain bill, crush, and mash thickness
- **Flow rate** — must be slow and gentle; aggressive pumping disturbs the grain bed and defeats the purpose
- **Return position** — wort returned to the top of the mash must land gently, not disturb the surface; a vorlauf plate or gentle spray prevents channeling
- **Clarity criterion** — wort is ready when it runs without visible grain particles; "clear" does not mean optically transparent, just particle-free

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
**filter** — Vorlauf is `filter` applied to the grain bed itself: it passes wort through a predicate (particle-free?) and returns only the elements that pass. Like `filter(isClean, wort)`, vorlauf recirculates until the condition is met. The grain bed is not the filter medium — vorlauf *establishes* the grain bed *as* the filter medium, which is why it must precede lauter. You don't filter with a filter you haven't built yet.
