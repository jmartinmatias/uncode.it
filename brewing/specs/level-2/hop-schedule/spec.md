---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: scheduler
---

# Hop Schedule — L2 Brewing Primitive

## Primitive
The structured plan of hop additions through the brewing process specifying variety, quantity, timing, and purpose for each addition; determines the beer's bitterness level and aromatic profile.

## Role
The hop schedule is the architectural plan for a beer's hop character. It is not a single decision but a series of precisely timed interventions. A complex IPA might have six or more hop additions: a 60-minute bittering charge, a 15-minute addition for balance, a flameout addition for aroma, a whirlpool addition during chilling for biotransformation, and two dry-hop additions at different stages of fermentation. Each addition plays a different role. The schedule encodes the brewer's aromatic vision and the specific hop chemistry required to execute it. Every style has a characteristic hop schedule structure.

## Properties
- **Bittering addition** — typically 60 minutes; defines IBU; variety chosen for clean bittering character
- **Aroma additions** — last 15 minutes to flameout; volatile oil retention; variety chosen for aroma
- **Whirlpool addition** — post-flameout at 80–90°C; aromatic oil extraction; biotransformation potential
- **Dry-hop addition** — cold-side; no bitterness; maximum aroma; timing and temperature determine extraction
- **Total IBU** — calculated from all boil additions using utilization formulas
- **Hop variety selection** — each position in the schedule may use different varieties for specific contributions

## Behavior
```
Given: target beer style with defined IBU and aroma profile
Apply: design additions at each schedule position to meet targets
Yield: beer with calculated bitterness from early additions;
       aromatic profile matching variety selection at late and cold additions
```

## Interactions
- **hops** — the ingredient being scheduled
- **hop** operation — each scheduled event is a hop operation at a defined time
- **IBU** — calculated from schedule's early additions
- **boil** — the temporal container within which bittering additions occur
- **dry-hopping** — the technique that populates the cold-side positions in the schedule

## Failure Modes
- **IBU calculation error** — wrong utilization factor; bitterness misses target
- **All bittering hops** — no aroma additions; one-dimensional, bitterness-only hop character
- **Variety mismatch** — bittering hops with strong aroma character add unwanted flavor; aroma hops for bitterness = expense
- **Inconsistent schedule execution** — timing errors; different IBU and aroma batch-to-batch

## Composes Into
- **recipe** — hop schedule is a core component of recipe specification
- **balance** — IBU from schedule is compared to OG from grain bill
- **IBU** — the calculated output of the schedule's bittering additions

## uncode.it Analog
**scheduler** — Hop schedule is the `scheduler` primitive: a structured plan of `tap` operations organized by timing and purpose. Like a `scheduler` that dispatches tasks at defined points in a process, the hop schedule dispatches hop additions at precisely defined moments in the brewing process, each with a defined role and defined output.
