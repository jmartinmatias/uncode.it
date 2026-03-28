---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Lauter — L1 Brewing Primitive

## Primitive
Separate the sweet wort from the grain solids using the grain husk bed as a natural filter medium.

## Role
Lautering is brewing's primary separation operation. After mashing converts starch to sugar, the sweet liquid (wort) must be separated from the grain solids. The grain husks — preserved during milling — form a natural filter bed. Wort drains through this bed, leaving behind the spent grain. The lautering vessel has a false bottom or slotted manifold that supports the grain bed while allowing wort to drain below. Flow rate must be controlled: too fast tears the grain bed and produces cloudy wort; too slow risks the mash cooling and the bed setting. First runnings are the richest wort; subsequent sparge water dilutes residual sugars from the grain.

## Properties
- **Grain bed filter** — husks form a packed bed; wort clarifies as it percolates through
- **False bottom/manifold** — physical support that holds the grain bed above the drain
- **Vorlauf** — recirculation of initial cloudy runnings until wort clears before collecting
- **Runoff rate** — controlled by valve; typically 1–2 L/min for homebrew scale
- **Clarity** — lautering produces clear wort; some grain particles inevitable in first runnings

## Behavior
```
Given: mash in lauter tun with intact grain bed and false bottom
Apply: open valve to allow wort to drain; vorlauf until clear; then collect
Yield: clear sweet wort in kettle; spent grain retained in lauter tun;
       separation produces the liquid substrate for boiling
```

## Interactions
- **mill** — husk preservation during milling is a prerequisite for lauter function
- **sparge** — hot water added during lautering to rinse remaining sugars from grain
- **wort** — the liquid product of lautering
- **mash** — precedes lautering; mash temperature must remain stable during lauter

## Failure Modes
- **Stuck sparge** — grain bed compacts; flow stops; overcrushed grain or gelatinous adjuncts
- **Set mash** — excessive beta-glucans (oats, rye) form gel; prevents drainage without rice hulls
- **Channeling** — wort finds fast paths through grain bed; bypasses filter; poor clarity and extraction
- **Over-sparging** — excessive sparge water dilutes wort and extracts tannins from husks

## Composes Into
- **sparge** — follows lautering; rinses grain bed with hot water
- **wort** — lautering produces the clear wort that goes to the kettle
- **recipe** — expected lauter efficiency is a recipe parameter

## uncode.it Analog
**filter** — Lauter is the `filter` primitive: it separates a heterogeneous mixture into its desired component (sweet wort) and residue (spent grain). Like `filter` which passes elements through a predicate and returns only those matching the condition, lautering passes the mash through the grain bed and returns only the liquid portion the recipe requires.
