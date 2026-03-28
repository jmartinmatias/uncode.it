---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: continuation
---

# Fermentation-Profile — L2 Brewing Structure

## Primitive
The designed temporal plan for fermentation: the sequence of temperature targets, hold durations, and transition points from pitching through crash that define the conditions under which yeast transforms wort into beer.

## Role
`mash-structure` is the plan for the mash. `fermentation-profile` is the plan for fermentation. The symmetry is exact and the omission of one while having the other is the gap this structure fills.

Fermentation is not a single event at a single temperature. It is a multi-stage process with distinct phases, each with different optimal conditions:

1. **Lag phase** (0–12 hours): yeast adapts to the wort environment, synthesizes sterols and unsaturated fatty acids using dissolved oxygen, begins cell growth. Temperature during lag affects initial ester formation and yeast stress.
2. **Growth phase** (12–36 hours): rapid cell multiplication, vigorous CO2 production, krausen forms. The most active flavor-compound-producing period.
3. **Attenuation phase** (2–7 days): primary sugar consumption, gravity drops toward terminal. Temperature control most critical here for flavor balance.
4. **Diacetyl rest** (if required): raising temperature to 68–72°F for 24–48 hours before crash allows yeast to reabsorb diacetyl precursors. Omitting this step when the yeast requires it produces butter-flavored beer.
5. **Cold crash**: rapid temperature reduction to 32–38°F to flocculate yeast and protein.

A brewer who does not design this profile in advance is improvising each step. A brewer with a fermentation-profile executes a plan.

## Properties
- **Pitch temperature** — temperature at which yeast is added to wort; typically 65–68°F for ales, 48–54°F for lagers; affects initial ester production
- **Primary temperature** — hold temperature for active fermentation; strain-specific; lower = cleaner; higher = more esters
- **Ramp schedule** — planned temperature increases toward end of fermentation; some profiles ramp up 1°F/day as fermentation slows
- **Diacetyl rest** — temperature (typically 68–72°F), duration (24–72 hours), and trigger (gravity within 2–4 points of FG); not all strains require this
- **Crash target** — final temperature (32–38°F) and duration (24–72 hours); triggered when FG is stable across two readings 48 hours apart

## Behavior
```
Given: yeast-profile (strain characteristics) + target beer style + recipe OG/FG targets
Apply: design temperature sequence:
       pitch_temp → primary_temp (hold until 75% attenuation)
       → ramp to diacetyl_rest (hold 24-48h if strain requires)
       → crash to 32-38°F (hold 24-72h)
Yield: a time-temperature plan that, when executed, produces the target flavor profile
       and fermentation completeness for the chosen yeast strain and beer style
```

## Interactions
- **yeast-profile** — fermentation-profile is parameterized by the yeast strain's temperature range, diacetyl production tendency, and flocculation behavior
- **ferment** — the L1 operation executes within the conditions the fermentation-profile defines
- **cold-crash** — cold-crash is the terminal stage of the fermentation-profile; the two compose sequentially
- **attenuation** — fermentation-profile determines when the attenuation stage is complete (gravity stable = profile can advance to next stage)
- **measure** — the profile's transition triggers (75% attenuation, stable FG, diacetyl clearance) are detected through measurement

## Failure Modes
- **No profile designed** — brewer pitches and monitors passively; catches problems after they've developed rather than preventing them through planned conditions
- **Skipping diacetyl rest for a diacetyl-prone strain** — particularly lager strains and some English ales; produces irreversible butter off-flavor if yeast is crashed before reabsorption
- **Crashing before fermentation complete** — triggers at fixed time rather than gravity-based signal; residual fermentables cause overcarbonation in package
- **Temperature ramp too fast** — thermal shock stresses yeast; fusel production increases; clarity and flavor suffer
- **Same profile for all strains** — a kveik profile applied to a German lager strain, or vice versa; yeast operates outside its designed conditions

## Composes Into
- **recipe** — a complete recipe includes a fermentation-profile alongside grain-bill, hop-schedule, mash-structure, and water-profile
- **lager-process** — lager fermentation profiles are multi-week with extended lagering phases; the profile structure captures this complexity
- **yeast-bank** — tracking fermentation-profiles used with each yeast generation informs repitching decisions

## uncode.it Analog
**continuation** — Fermentation profile is `continuation`: it encodes what happens next at each stage of fermentation — after primary, continue with diacetyl rest; after diacetyl rest, continue with gradual cool; after cool, continue with cold crash. Like a `continuation` that captures the rest of the computation from a given point forward, the fermentation profile captures the rest of the biological transformation from any given stage forward, defining the complete path from pitched wort to packaged beer.
