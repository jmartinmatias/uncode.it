---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: timeout
---

# Ice Program — L6 Mixology System

## Primitive
Ice as a serious ingredient: large format (slow dilution), crushed (fast dilution), clear vs. cloudy, specialty shapes; systematic ice management.

## Role
The ice program is the system that treats ice as a first-class ingredient rather than a utility. At a bar that has thought seriously about ice, the ice selection for each cocktail is as deliberate as the spirit selection. A 2-inch clear cube in a spirit-forward cocktail dilutes slowly and looks spectacular. Crushed ice in a swizzle dilutes rapidly and creates the right chill signature. Pebble ice in a Frosé melts instantly for the blended format. The ice program ensures that the right ice is available, in the right format, at the right time, for each cocktail.

## Properties
- **Large clear cubes** — 1.5–2 inch; slow dilution; used in rocks-format spirit-forward cocktails; visual statement
- **Cracked ice** — medium format; used in mixing glass for stirring; surface area appropriate for 30-rotation chill
- **Crushed/pebble** — fast dilution; swizzles, juleps, tiki cocktails; creates the right rapid chill and texture
- **Service ice** — standard ice machine output; fills highball glasses and shaker tins
- **Clear ice production** — directional freezing or specialized molds; removes cloudiness from trapped air and minerals

## Behavior
```
Given: a bar menu requiring different ice formats for different cocktail categories
Apply: produce or procure appropriate ice formats; store in dedicated wells or containers;
       assign ice format to each cocktail category in the spec system
Yield: each cocktail receives the correct ice format; dilution rates are appropriate for
       the cocktail's serving format; visual quality is consistent
```

## Interactions
- **ice** — the atom; ice-program is the system for managing it
- **temperature** — ice program manages the temperature delivery system
- **mise-en-place** — ice preparation is part of daily mise en place
- **spec-system** — specs specify ice format as part of the cocktail specification

## Failure Modes
- **No ice format differentiation** — all cocktails served with standard commercial ice; dilution wrong for many formats
- **Wet ice in shaker** — partially melted ice dilutes before shaking begins; over-diluted cocktails
- **Cloudy ice in premium cocktails** — visual quality mismatched to cocktail quality; undermines presentation
- **Running out of large cubes** — no contingency for premium ice; spirit-forward cocktails served with wrong ice

## Composes Into
- **mise-en-place** — ice prep is the highest-priority mise en place activity
- **spec-system** — ice format specified in every cocktail spec

## uncode.it Analog
**timeout** — The ice program is the timeout system: it manages the rate controllers (ice formats) that determine how long the transformation takes. Different ice formats are different timeout durations — large clear ice is a long timeout (slow dilution), crushed ice is a short timeout (fast dilution). The ice program ensures the right timeout is available for each operation, so that every transformation completes at the intended rate.
