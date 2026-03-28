---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: push
---

# Hop — L1 Brewing Primitive

## Primitive
Add hops at a defined point in the brewing process; timing determines whether alpha acid isomerization (bitterness) or aromatic oil retention (aroma) is the primary contribution.

## Role
Hopping is not a single event — it is a scheduled sequence of taps into the wort or beer at precisely defined points, each delivering a different contribution. A 60-minute addition at boil start maximizes alpha acid isomerization into bitterness. A 10-minute addition contributes some bitterness plus aroma. A flameout addition at whirlpool temperature (80–90°C) allows aromatic oil extraction without significant isomerization. A dry-hop addition post-fermentation adds pure aroma without any bitterness. The brewer designs a hop schedule as a composition of these interventions, each at its specific tap point.

## Properties
- **60-minute addition** — maximum bittering; alpha acid isomerization near complete; aromatics largely lost
- **15–30 minute addition** — balanced bitterness and some aroma; transition zone
- **Flameout/whirlpool** — aroma-first; temperature 80–90°C allows oil extraction without full isomerization
- **Dry-hop** — no bitterness; pure aroma; cold-side addition post-fermentation or late fermentation
- **Biotransformation hop** — added during active fermentation; yeast enzymes transform oil compounds into new tropical aromas

## Behavior
```
Given: wort or fermenting beer; defined hop variety; defined process point
Apply: hop addition at the timed point
Yield: contribution specific to timing: bitterness (early), aroma (late/dry),
       biotransformed new compounds (during active fermentation)
```

## Interactions
- **hops** — the ingredient being added
- **boil** — the environment where timing determines isomerization extent
- **yeast** — biotransformation during active fermentation transforms hop oils
- **hop-schedule** — the structural plan that organizes all hop operations
- **IBU** — the calculated bitterness output of early hop additions

## Failure Modes
- **Wrong timing** — adding bittering hops at flameout; expected IBU not achieved
- **Hop addition to cold wort** — post-chill additions without proper steep; poor extraction
- **Oxidizing dry-hop** — oxygen exposure during late hop additions; degraded aroma
- **Hop debris in fermenter** — unfiltered pellet matter can clog transfers or introduce off-flavors

## Composes Into
- **hop-schedule** — the L2 structure that organizes all hop operations
- **IBU** — the bitterness output of early hop additions
- **dry-hopping** — the L3 technique specifically using the post-fermentation hop operation

## uncode.it Analog
**push** — Hop is `push`: it pushes hop compounds — bittering alpha acids, aroma oils, polyphenols — into the wort stream at a defined point in the boil. Like `push` which adds an element to a collection or stream, hop additions push flavor and bittering compounds into the wort where they will be extracted, isomerized, or retained depending on the temperature and contact time at which they were pushed.
