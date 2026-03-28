---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: compare
---

# Comparable Analysis — L3 Investing Primitive

## Primitive
Value an asset by comparing it to similar assets currently trading in the market using standardized multiples (P/E, EV/EBITDA, P/B); faster than DCF but inherits market mispricing when the sector is systematically over- or under-valued.

## Role
Comparable analysis grounds valuation in market reality rather than model assumptions. When a business trades at 15x earnings while its closest competitors trade at 20-25x, there is likely either a discount worth investigating or a problem worth understanding. Comps are especially useful for triangulating DCF outputs and for industries where certain multiples have historical stability (banks and P/B, REITs and FFO multiples, consumer staples and P/E). They are least useful when the entire sector is mispriced — as occurred in 1999, when comps-based valuation of internet businesses generated valuations that DCF would have rejected.

## Properties
- **Peer selection criticality** — the comp set must include genuinely comparable businesses (similar growth, margins, capital intensity, quality); wrong peers produce wrong conclusions
- **Multiple selection** — different multiples are appropriate for different businesses; EV/EBITDA for capital-intensive businesses, P/E for simple businesses, EV/Revenue for high-growth businesses
- **Multiple-to-multiple comparison** — comparing companies requires normalizing for differences in leverage, accounting policy, and one-time items
- **Historical multiple context** — the current multiple should be compared to its own history; a company at 20x P/E is cheap if it historically traded at 30x and expensive if it historically traded at 12x
- **Market cycle sensitivity** — in bubble periods, all comps are expensive; in crashes, all comps are cheap; comps cannot be relied upon when the reference class is systematically mispriced

## Behavior
```
Given: an asset and a set of comparable businesses or transactions
Apply: calculate standardized multiples for each comp (EV/EBITDA, P/E, P/B); determine where the subject asset should trade relative to comps given its quality and growth differences
Yield: an implied value range for the subject asset based on the comp set, with adjustments for quality and growth differentials
```

## Interactions
- **valuation** — comparable analysis produces an alternative valuation to triangulate against DCF
- **DCF-valuation** — the two techniques should triangulate; large divergence requires investigation
- **fundamental-analysis** — comps require understanding why businesses differ in order to justify multiple premiums or discounts
- **benchmark** — comps are a form of benchmarking against market peers rather than index returns

## Failure Modes
- **Circular mispricing** — using comps to value a sector that is systematically overvalued; all comps look cheap relative to each other during a bubble
- **Bad comp selection** — comparing businesses that are superficially similar but fundamentally different (e.g., comparing a commodity chemical company to a specialty chemical company)
- **Multiple arbitrage illusion** — expecting a discount multiple to expand toward comps when the discount reflects real business differences
- **Ignoring cycle position** — applying peak multiples in a cyclical industry to trough earnings

## Composes Into
- **valuation** — comps produce an alternative valuation estimate
- **fundamental-analysis** — comps triangulate fundamental analysis
- **due-diligence** — comps are part of the standard due diligence framework

## uncode.it Analog
**compare** — Comparable analysis is `compare` applied to businesses: it takes the subject asset and a reference set and returns the relative position of the subject. Like `compare(subject, reference_class)` that tells you whether subject is above or below the reference, comparable analysis tells you whether the subject's valuation multiple is above or below its peers — and whether that gap is justified or exploitable.
