---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Boil — L1 Brewing Primitive

## Primitive
Heat wort to a vigorous boil to sterilize, concentrate, isomerize hop acids, precipitate proteins, and drive off undesirable volatile compounds.

## Role
The boil is the great clarifying operation of brewing. In 60–90 minutes of vigorous boiling, many things happen simultaneously: the wort is sterilized; hop alpha acids isomerize to produce bitterness; DMS (dimethyl sulfide, smelling of creamed corn) volatilizes and escapes; proteins and polyphenols coagulate into the hot break and precipitate; wort concentrates as water evaporates, raising gravity to target. The timing of hop additions during the boil determines bitterness vs. aroma — early additions (60 min) maximize isomerization for bitterness; late additions (5–0 min) preserve aromatic oils that would otherwise boil off.

## Properties
- **Duration** — 60–90 minutes standard; 30 minutes possible with no-chill approaches; longer for high-gravity concentration
- **Rolling boil** — vigorous enough to drive off DMS and promote protein coagulation; not so vigorous as to cause excessive evaporation
- **Hop isomerization** — alpha acids require boiling temperature and time; isomerization peaks at ~60 minutes
- **Hot break** — protein-polyphenol coagulation; large visible flakes; precursor to wort clarity
- **Evaporation rate** — typically 10–15% per hour; affects pre-boil to post-boil gravity

## Behavior
```
Given: sweet pre-boil wort at defined volume and gravity
Apply: bring to rolling boil; add hops per schedule; maintain boil for defined duration
Yield: sterilized, hop-bittered wort at target gravity with hot break;
       DMS and other volatiles expelled; wort concentrated to pre-fermentation volume
```

## Interactions
- **hops** — primary interaction; timing of additions determines IBU contribution
- **temperature** — must reach 100°C for isomerization and sterilization; vigorous rolling important
- **gravity** — evaporation concentrates wort; boil duration affects final gravity
- **chill** — immediately follows boil; must cool wort quickly to prevent DMS reformation and contamination

## Failure Modes
- **Under-boil** — DMS persists; poor hot break; low hop utilization; sterilization incomplete
- **Boil-over** — foam erupts from kettle; lost wort; burns; mess
- **Excessive evaporation** — wort concentrated too high; dilution required; changes mineral balance
- **Hop addition timing errors** — wrong time alters IBU vs. aroma balance

## Composes Into
- **wort** — boiling produces finished wort ready for fermentation
- **hop-schedule** — the plan for timed hop additions during boil
- **recipe** — boil duration and volume are explicit recipe parameters

## uncode.it Analog
**apply** — Boil is the `apply` primitive applied at scale: it applies multiple simultaneous transformations (sterilization, isomerization, coagulation, concentration, volatilization) to the wort in a single controlled operation. Like `apply` which executes a function with defined inputs and produces transformed outputs, boiling applies a battery of physical and chemical transformations to wort and yields a fundamentally different product.
