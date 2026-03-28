---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: tap
---

# Whirlpool Hopping — L3 Brewing Primitive

## Primitive
Add hops after flame-out during a whirlpool rest at 70–85°C; extracts maximum aromatic oil while limiting isomerization, enabling high-aroma additions without proportional bitterness increase.

## Role
Whirlpool hopping exploits the temperature window between full boil (maximum isomerization) and cool (no isomerization). At 70–85°C, hop aromatic oils extract readily from pellets into the wort, but alpha acid isomerization is significantly reduced compared to a rolling boil. The brewer can add large quantities of aromatic hops at flameout or during the whirlpool rest to achieve intense hop aroma without the bitterness level those quantities would produce at boil. This is the technique behind modern juicy IPAs where hop character is aroma-first: tropical, citrusy, soft — rather than bitter-first. The whirlpool temperature, duration, and hop quantity are all recipe variables.

## Properties
- **Temperature range** — 70–85°C; above 85°C approaches full isomerization; below 70°C limits extraction
- **Isomerization at temperature** — roughly 10–20% of equivalent boil addition; significant but not dominant
- **Aromatic oil extraction** — high; oils are soluble at these temperatures and transfer to wort efficiently
- **Biotransformation setup** — whirlpool hops can interact with active yeast during lag phase
- **Stand time** — 15–30 minute whirlpool rest; longer increases both aroma and isomerization

## Behavior
```
Given: wort at flameout; defined hop addition for whirlpool
Apply: add hops at defined post-boil temperature; whirlpool or steep for defined time
Yield: wort with elevated aromatic oil content and moderate IBU contribution;
       aroma-forward profile in finished beer
```

## Interactions
- **hops** — aromatic varieties chosen for specific oil character (myrcene, geraniol, linalool)
- **temperature** — determines extraction rate and isomerization extent
- **hop-schedule** — whirlpool is a scheduled position within the hop additions plan
- **chill** — follows whirlpool; chilling stops the rest

## Failure Modes
- **Too high temperature** — excessive isomerization; unexpected bitterness addition
- **Too short stand** — inadequate oil extraction; aroma investment wasted
- **Oxygen exposure during whirlpool** — aroma compounds oxidize; reduced quality
- **Wrong varieties** — high myrcene varieties can produce harsh onion/garlic from excess contact

## Composes Into
- **hop-schedule** — whirlpool is a defined position in the schedule
- **ale** — NEIPA and modern IPA rely heavily on whirlpool hopping
- **american-craft** — whirlpool hopping is a defining American craft technique

## uncode.it Analog
**tap** — Whirlpool hopping is the `tap` primitive at the boil-fermentation boundary: it taps into the process at a precisely chosen moment (post-boil, pre-fermentation) to add aroma influence without the full consequences of boil addition. Like `tap` which intercepts a pipeline without consuming it, whirlpool hopping intercepts the wort at a specific temperature window to extract aroma without the full bitterness cost of boil hopping.
