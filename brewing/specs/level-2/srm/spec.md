---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: observe
---

# SRM — L2 Brewing Primitive

## Primitive
Standard Reference Method; the numeric color scale for beer from pale straw to opaque black; calculated from grain bill composition and batch volume.

## Role
SRM is beer's color specification. It provides a standard numeric scale (2–40+) that maps pale straw lager (2 SRM) through amber ales (15 SRM) to dark porter (30 SRM) and opaque stout (40+ SRM). SRM is calculated from the color contributions of each malt in the grain bill, scaled by quantity and batch volume. The color creates expectation — a beer's color communicates flavor cues to the drinker before a single sip. A hazy orange NEIPA (5–8 SRM) signals tropical fruit; a deep ruby red Irish red ale (18 SRM) signals caramel and toast; a black stout (40 SRM) signals roast and coffee. Color and flavor are correlated, not causal, but the signal is real.

## Properties
- **Scale** — 1 (nearly colorless) to 40+ (opaque black); each unit represents specific light absorbance
- **Malt Colour Units (MCU)** — intermediate calculation: (grain color in °L × grain weight in lbs) / batch volume in gallons
- **Morey formula** — SRM = 1.4922 × MCU^0.6859; most accurate for homebrewers
- **Lovibond (°L)** — older malt color scale; approximately equal to SRM at low values
- **EBC** — European color scale; EBC ≈ SRM × 1.97

## Behavior
```
Given: grain bill with defined malt colors and quantities; batch volume
Apply: MCU calculation followed by Morey formula (or equivalent)
Yield: predicted beer color as SRM value;
       brewer can verify against style guidelines or adjust grain bill to hit target
```

## Interactions
- **malt** — malt kilning temperature determines malt color contribution
- **grain-bill** — SRM is calculated from the grain bill composition
- **recipe** — target SRM is a recipe specification; must match style range

## Failure Modes
- **Calculation without reference** — SRM value without comparison to style range; meaningless
- **Color masking opacity** — very dark beers are measured at different path lengths; standard calculation breaks down
- **Stale malt color drift** — old specialty malts may have different color than fresh; measured vs. expected difference
- **Filtering/fining effects** — centrifugation or fining can remove color compounds; calculated SRM may differ from actual

## Composes Into
- **recipe** — target SRM is a core recipe visual specification
- **grain-bill** — color emerges from grain bill composition

## uncode.it Analog
**observe** — SRM is `observe`: it observes the beer's color as a single scalar value without interpretation — a passive measurement of light absorption that tells you what you see. Like `observe` which reads a value from the world without changing it, SRM reads the color present in the beer. The meaning of that color (is it correct for the style?) requires a separate compare operation; SRM itself is pure observation.
