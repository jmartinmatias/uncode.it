---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: timeout
---

# Ice — L0 Mixology Primitive

## Primitive
The temperature and dilution control medium; shape and density determine dilution rate.

## Role
Ice performs two operations simultaneously and inseparably: it chills and it dilutes. The bartender's job is to achieve the right amount of both at the same time. Ice is not merely a convenience — it is an ingredient with specific properties that determine the cocktail's final texture, temperature, and integration. A bartender who does not think about ice is not thinking about the cocktail.

## Properties
- **Shape/format** — large cubes (slow dilution, slow chill), cracked ice (medium), crushed ice (fast dilution, fast chill), rocks (standard serving), clear vs. cloudy
- **Density** — clear ice is denser; melts more slowly; dilutes less in the same time period
- **Temperature** — ice at -18°C (freezer temperature) dilutes more slowly than ice near 0°C (service temperature)
- **Surface area** — more surface area = faster chilling and dilution; crushed ice dilutes a cocktail fastest
- **Freshness** — old ice absorbs freezer odors; can impart off-flavors; ice quality matters

## Behavior
```
Given: a cocktail at room temperature above serving strength
Apply: ice of specified format during stirring or shaking (or in serving glass)
Yield: cocktail at 0–4°C with 20–30% dilution from ice melt;
       flavors integrated; ethanol softened; texture appropriate for format
```

## Interactions
- **water** — ice is the delivery mechanism for controlled water dilution
- **temperature** — ice provides the thermal sink; colder starting ice = less dilution required for same chill
- **shake/stir** — technique determines how quickly ice melts and how much dilution occurs
- **spirit** — higher-proof spirits require more dilution; ice quantity and time adjusted accordingly

## Failure Modes
- **Insufficient ice** — drink does not chill properly; over-dilutes as warm water melts faster
- **Wet ice** — already partially melted ice adds too much water before shaking begins; over-dilution
- **Wrong format** — large cube in a swizzle that needs crushed ice for rapid dilution and texture
- **Old or contaminated ice** — off-flavors from freezer absorption; the invisible source of bad cocktails
- **No ice in serving glass** — drink warms quickly; temperature changes flavor perception significantly

## Composes Into
- **shake** — ice is the required medium for chilling and diluting in the shaker
- **stir** — ice in the mixing glass chills and dilutes simultaneously
- **highball** — ice in serving glass maintains temperature throughout drinking time
- **ice-program** — bar system for managing ice as a serious ingredient at scale

## uncode.it Analog
**timeout** — Ice is the timeout primitive: it controls the rate of transformation over time. The longer the ice is in contact with the cocktail (during shaking, stirring, or service), the more it transforms it — chilling and diluting in proportion to time. A cocktail with too little ice-time is under-transformed; too much is over-diluted. Just as a timeout governs how long a process runs before it is stopped, ice governs how long the transformation continues.
