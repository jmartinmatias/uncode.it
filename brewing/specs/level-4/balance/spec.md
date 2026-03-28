---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: ratio
---

# Balance — L4 Brewing Primitive

## Primitive
The designed relationship between bitterness (IBU) and malt sweetness (OG); every beer style occupies a characteristic position on the balance axis; the fundamental design decision of recipe formulation.

## Role
Balance is the master pattern of beer design. Every beer positions itself on the axis between malt sweetness and hop bitterness, and that position defines the style. The BU:GU ratio (Bitterness Units to Gravity Units) quantifies this: a 1.060 OG beer with 60 IBU has a BU:GU of 1.0 — highly bitter; the same beer with 25 IBU has a ratio of 0.42 — malt-forward. West Coast IPA sits at 0.8–1.0; English bitter at 0.4–0.6; sweet stout below 0.3. The pattern is universal but its expression varies enormously. A balanced beer is not a 1:1 ratio — it is a beer where the malt and hop characters complement rather than fight each other, at whatever ratio the style requires.

## Properties
- **BU:GU ratio** — IBU divided by (OG - 1000); expresses balance numerically
- **Malt-forward styles** — BU:GU < 0.4; sweetness dominates; porter, sweet stout, bock
- **Balanced styles** — BU:GU 0.4–0.6; neither dominates; amber ale, märzen, ESB
- **Hop-forward styles** — BU:GU > 0.6; bitterness leads; IPA, bitter, pilsner
- **Perceived vs. calculated** — sulfate amplifies perceived bitterness; residual sweetness masks it; calculated ratio is approximate
- **Style reference** — BJCP and other style guides encode historical balance expectations per style

## Behavior
```
Given: target style with characteristic balance position; recipe under development
Apply: adjust grain bill OG and hop schedule IBU to achieve target BU:GU ratio
Yield: beer whose malt and hop characters are in the relationship the style requires;
       neither element dominates inappropriately
```

## Interactions
- **IBU** — bitterness side of the balance
- **grain-bill** — OG side of the balance
- **water-profile** — sulfate:chloride ratio amplifies or softens perceived hop bitterness
- **attenuation** — residual sweetness from lower attenuation affects perceived balance

## Failure Modes
- **Bitter without malt support** — high IBU in a low-OG beer; harsh, thin, unpleasant
- **Malt without bitterness** — sweet, cloying beer without hop counterweight; one-dimensional
- **Ignoring water chemistry** — calculated balance different from perceived; sulfate and chloride not considered
- **Style-incorrect balance** — applying West Coast IPA balance ratios to an English mild; fundamental style miss

## Composes Into
- **recipe** — balance is the primary architectural decision in recipe design
- **style-tradition frameworks** — each framework encodes its characteristic balance expectations

## uncode.it Analog
**ratio** — Balance is the `ratio` primitive: the invariant proportion between two values (IBU and OG) that defines the character of the system. Like `ratio` which expresses the invariant relationship between quantities, the balance ratio expresses the invariant malt-hop relationship that defines a style's character — it scales with the beer's size but its proportional expression remains.
