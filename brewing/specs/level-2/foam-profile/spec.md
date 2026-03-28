---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: render
---

# Foam Profile — L2 Brewing Structure

## Primitive
The target specification for a beer's head: height, retention time, bubble size, lacing, and hue; the structure that defines acceptable foam character and identifies which ingredient and process variables are responsible for achieving it.

## Role
Foam is the first sensory impression a beer makes. Before the drinker tastes, smells, or observes the beer's color, they see the head. A dense, white, persistent head signals freshness, carbonation health, and protein integrity. A thin, quickly collapsing head signals the opposite — regardless of what the beer tastes like. Foam is not cosmetic; it is diagnostic.

The foam-profile structure exists because foam depends on at least five distinct, independent variables — and the brewer who does not define a target cannot diagnose a deviation. A poor head could be caused by detergent residue in the glass, insufficient high-molecular-weight proteins in the malt, low hop iso-alpha acid content, excess lipids from adjuncts or handling, over-carbonation that collapses bubbles faster than they form, or serving temperature that is too warm. Without a foam profile, "the head is bad" is all you know. With one, you know what you were targeting, what you observed, and which variable most likely caused the gap.

**Head hue** is determined by malt: pale malt produces white foam; crystal malt produces slightly off-white; wheat malt produces bright white (wheat lipid transfer proteins are strongly foam-positive); roasted malt produces tan to brown foam. Head hue is not a defect marker — it is a style marker. A stout with white foam would be incongruous.

**Head retention** is the quantified decay time. The Sigma value (S) measures seconds for the head to fall from a defined height; the half-life method measures time for foam coverage to drop by 50%. Both serve the same purpose: a number the brewer can compare batch to batch.

## Properties
- **Target head height** — style-dependent; German hefeweizen 3–5 cm traditional; lager 2–3 cm; stout 1–2 cm dense; American lager 1 cm acceptable
- **Retention time (half-life)** — time for foam coverage to halve; target ≥90 seconds for most styles; ≥120 seconds for wheat beers; <60 seconds indicates a foam-positive deficiency
- **Bubble size** — small, uniform bubbles (CO₂ nucleation at microscale, or nitrogen) persist longer than large irregular bubbles; coarse bubbles indicate low protein or high lipid content
- **Hue** — white (pale malt, wheat), off-white (crystal malt, mild oxidation), tan (moderate roast), brown (heavy roast, dark malt); style-appropriate hue is a quality indicator
- **Lacing** — pattern of foam left on the glass as the beer is consumed; good lacing indicates protein-hop complex integrity; absent lacing indicates lipid contamination or insufficient iso-alpha acids
- **Foam-positive compounds** — high-molecular-weight proteins (from malt), iso-alpha acids (from hops), glycoproteins (from yeast cell walls); all three contribute to foam stability
- **Foam-negative compounds** — lipids (from grain adjuncts, oats, flaked corn, oils from dry-hop pellets at high rates), ethanol (above 8% ABV progressively reduces foam), detergents (even trace amounts collapse foam completely)

## Behavior
```
Given: target beer style with defined head character expectations
Apply: specify target head height, retention half-life, hue, and lacing character
       → identify grain bill's protein contribution (base malt protein %, wheat addition)
       → verify hop iso-alpha acid rate supports foam stability
       → assess adjunct lipid risk (oats, flaked corn, high-rate dry-hop)
Yield: foam profile specification linking target character to the variables
       that produce or undermine it; diagnostic framework for head quality deviation
```

## Interactions
- **malt** — the primary source of foam-positive high-molecular-weight proteins and melanoidins; malt protein content and modification level determine the protein substrate
- **hops** — iso-alpha acids (bitterness compounds) are the primary foam stabilizers; they bind to foam proteins and stiffen the bubble wall; a beer with insufficient IBU has inherently weaker foam
- **yeast** — glycoproteins from yeast cell walls contribute foam stability; highly flocculent yeast that drops completely clear also removes some foam-positive material
- **carbonation-profile** — carbonation level determines bubble density at the surface; over-carbonation produces coarse short-lived bubbles; under-carbonation produces insufficient head
- **serving-gas-profile** — nitrogen micro-bubbles produce denser, more persistent foam than CO₂; the serving gas profile directly determines bubble size and head persistence
- **fining** — silica gel fining selectively removes foam-negative proteins; isinglass and gelatin are foam-neutral; finings selection affects foam profile

## Failure Modes
- **Detergent contamination** — trace detergent in the glass or on dispensing equipment collapses foam completely; the most common cause of no-head beer in service; test with water in a clean glass
- **High adjunct lipid load** — oats, flaked corn, flaked wheat at high percentages (>20%) contribute lipids that are foam-negative; high-protein oat stouts have inherent foam tension
- **Insufficient iso-alpha acids** — very low-IBU beers (<10 IBU) lack the foam stabilization that hop bitterness compounds provide; foam collapses quickly regardless of protein content
- **High ABV without compensation** — ethanol above 8% progressively disrupts foam structure; high-gravity beers benefit from higher protein content (wheat malt addition) or nitrogenation to compensate
- **Over-carbonation** — excessive dissolved CO₂ causes vigorous initial head that collapses quickly; coarse large bubbles; surface tension disrupted by rapid CO₂ evolution

## Composes Into
- **style-execution** — foam profile is part of the complete sensory specification for any style; alongside color (SRM) and bitterness (IBU), head character is a primary style-compliance metric
- **quality-control** — foam retention measurement (half-life or Sigma) is a standard QC checkpoint; declining foam retention across batches signals a process drift

## uncode.it Analog
**render** — Foam profile is `render`: it is the visible output of invisible computations — proteins, iso-alpha acids, carbonation, lipids, serving gas — rendered at the surface of the beer in a form the drinker directly perceives. Like `render` which takes an internal state and produces a visual representation of it, the foam profile is where the beer's internal composition is rendered visible. A collapsing head is a rendering error: it tells you that something in the internal state (low protein, lipid contamination, insufficient iso-alpha acids) did not render correctly to the surface.
