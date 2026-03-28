---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: timeout
---

# Chill — L1 Brewing Primitive

## Primitive
Rapidly cool boiled wort to yeast pitching temperature; stops all heat-driven reactions and prevents contamination during the vulnerable cooling window.

## Role
Chilling is the operation that ends the boil phase and begins the fermentation phase. Hot wort is the most hospitable environment for contaminating organisms — it is nutrient-rich, warm, and vulnerable. The chilling window must be minimized: every minute wort spends cooling slowly is a minute in which contamination can establish. Rapid chilling also promotes cold break — the cold precipitation of proteins and polyphenols that would otherwise produce haze or off-flavors in the finished beer. A counterflow or immersion chiller brings wort from boiling to pitching temperature (18–20°C for ale, 8–10°C for lager) in 20–30 minutes.

## Properties
- **Target temperature** — pitching temperature of the specific yeast strain; typically 18–20°C for ale, 8–12°C for lager
- **Speed** — faster is better; rapid cooling minimizes contamination risk and promotes cold break
- **Cold break** — protein-polyphenol precipitation at cold temperatures; produces clarity in finished beer
- **Counterflow chiller** — wort flows through copper coil against cold water flow; fastest and most efficient
- **Immersion chiller** — cold water coil immersed in kettle; simpler; effective for homebrew scale
- **No-chill** — wort transferred hot to sealed cube and cooled overnight; Australian technique; different flavor profile from extended heat exposure

## Behavior
```
Given: boiled wort at 100°C
Apply: rapid cooling via chiller to target pitching temperature
Yield: wort at defined pitching temperature with cold break precipitated;
       ready for yeast pitch; contamination risk minimized
```

## Interactions
- **temperature** — the target state is a specific temperature appropriate for the yeast being pitched
- **yeast** — pitching temperature directly affects early fermentation character and ester production
- **oxygen** — wort should be aerated/oxygenated at or just after chilling
- **boil** — immediately follows boil; ends heat-driven transformations

## Failure Modes
- **Slow chilling** — extended exposure to warm temperatures; DMS reformation; contamination risk
- **Under-chilling** — wort too warm at pitch; excessive early ester production; possible yeast stress
- **No cold break** — haze formation; polyphenol-protein complexes in finished beer
- **Contamination during chilling** — open wort cooling without sanitation; wild yeast or bacterial infection

## Composes Into
- **ferment** — chilling prepares wort for the fermentation operation
- **pitch** — follows chilling; yeast is added to chilled wort
- **recipe** — chilling approach (immersion, counterflow, no-chill) is an implicit recipe variable

## uncode.it Analog
**timeout** — Chill is the `timeout` primitive: it imposes a hard termination on the heat-driven phase of brewing and transitions to a new phase. Like `timeout` which interrupts a running process at a defined boundary, chilling forcibly ends the boil-phase chemistry and hands control to the fermentation phase.
