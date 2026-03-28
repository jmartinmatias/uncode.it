---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Temperature — L0 Mixology Primitive

## Primitive
The degree of chill or warmth; shapes aromatic expression, texture, and perceived flavor balance.

## Role
Temperature is a perception modifier. The same cocktail at 2°C and at 15°C is a different drink. Cold suppresses sweetness and amplifies bitterness; it reduces volatility, making aromatics less expressive; it creates a refreshing, clean impression. Warmth amplifies sweetness and aromatics, makes spirits more fragrant, and suits richer, more complex drinks. Understanding temperature means understanding that every flavor is relative to the temperature at which it is perceived.

## Properties
- **Serving temperature range** — most cocktails served at 0–5°C; hot cocktails 70–80°C; room temperature drinks rare
- **Sweetness perception** — cold suppresses sweetness perception; warm amplifies it
- **Aromatic expression** — cold reduces volatility; warm increases it; hot toddies smell more aromatic than cold cocktails
- **Texture effect** — cold increases viscosity slightly; makes cocktails feel fuller and more viscous
- **Relative perception** — temperature is always experienced relative to ambient conditions; the same cocktail feels different in summer vs. winter

## Behavior
```
Given: a cocktail at a specified formulation
Apply: temperature from 0°C (chilled) to 80°C (hot toddy range)
Yield: cocktail with flavor balance shifted; sweetness suppressed or amplified;
       aromatics expressed or suppressed; texture changed; overall impression transformed
```

## Interactions
- **ice** — the primary temperature control mechanism for cold cocktails; chilling and dilution inseparable
- **carbonation** — cold liquid holds CO2 more effectively; temperature determines carbonation longevity
- **aromatic** — temperature gates volatile aromatic release; expressed peel oils more aromatic on a warm glass
- **sugar** — perceived sweetness must be calibrated to serving temperature; a cocktail balanced warm will taste bitter cold

## Failure Modes
- **Serving warm** — chilled cocktail allowed to warm before reaching the guest; becomes sweet-and-heavy
- **Calibrating at wrong temperature** — tasting a cocktail at room temperature and then serving it cold; the balance shifts
- **Ignoring glassware temperature** — serving a cold cocktail in a warm glass; immediate temperature loss
- **Hot cocktail too hot** — above 80°C; burns the palate; alcohol and aromatics volatilize too aggressively

## Composes Into
- **shake** — shaking with ice produces the chilling operation that sets serving temperature
- **stir** — stirring with ice produces gentler chilling for spirit-forward cocktails
- **hot cocktail** — temperature as the organizing principle; the inverse of the standard chilled cocktail

## uncode.it Analog
**compare** — Temperature is the compare primitive: all flavor perception is relative, measured against temperature as the ambient baseline. Just as compare evaluates one value against another to determine relationship, temperature evaluates the cocktail's flavors against the thermal context of perception. A sweet component is only "sweet enough" relative to the temperature at which it is perceived. Change temperature and all comparisons reset.
