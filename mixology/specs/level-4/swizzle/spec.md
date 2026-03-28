---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: loop
---

# Swizzle — L4 Mixology Pattern

## Primitive
Built in glass over crushed ice and swizzled with a swizzle stick to dilute and chill; tropical and refreshing format.

## Role
The swizzle is the tropical-format cocktail that achieves its character through the swizzling technique. Unlike highballs (built and left) or stirred cocktails (chilled separately), the swizzle is made in the serving glass itself: ingredients built over crushed ice, then swizzled with a traditional swizzle stick (or bar spoon) rotated between the palms to spin rapidly. This vigorous in-glass stirring chills the exterior of the glass (often to the point of frosting), dilutes quickly with the crushed ice, and integrates the ingredients. The frosted glass is the signal that it's ready.

## Properties
- **Crushed ice** — mandatory; fine, fast-melting crushed ice chills and dilutes efficiently; provides the right texture
- **Swizzle technique** — stick placed to the glass bottom; palms rotate stick rapidly; ingredients integrate and ice frosts
- **Glass frost** — the swizzle is done when the glass exterior frosts; the classic indicator of sufficient chill
- **Tropical character** — rum-based; citrus; sometimes a float of dark rum; tropical spice components
- **Build-in-glass** — never shaken; the glass is the preparation vessel and the serving vessel

## Behavior
```
Given: spirit, citrus, sweetener, and modifier built over crushed ice in a Collins or swizzle glass
Apply: insert swizzle stick to bottom; rotate between palms rapidly until glass exterior frosts
Yield: thoroughly chilled, well-diluted cocktail with crushed ice texture; tropical character;
       glass frosted from rapid chilling; refreshing and cold
```

## Interactions
- **ice** — crushed ice is the structural element; it chills faster and dilutes more than standard ice
- **tropical-family** — swizzle is primarily a tropical and Caribbean cocktail format
- **build** — swizzle begins with the build operation; swizzling is the additional step
- **temperature** — the frost on the exterior is the target temperature indicator

## Failure Modes
- **Wrong ice** — standard ice cubes; insufficient chilling and dilution; glass never frosts
- **Insufficient swizzling** — underdiluted, insufficiently chilled; the cocktail is warm and under-integrated
- **Over-swizzling** — excessive dilution from too much swizzling; drink becomes watery
- **Wrong glass** — short rocks glass instead of tall Collins or swizzle glass; insufficient ice capacity

## Composes Into
- **tropical-family** — swizzle is the canonical preparation technique for the tropical family
- **punch** — swizzle technique scaled up to a punch bowl
- **rum-based cocktails** — swizzle is almost exclusively rum-forward

## uncode.it Analog
**loop** — Swizzle is the loop primitive: the rotating stick applies the same transformation (mixing, diluting, chilling) repeatedly until the termination condition is met (glass frosts). Each rotation is one iteration of the loop; the accumulated dilution and chill is the result of the loop's execution. The loop terminates when the output state (frosted glass) signals that sufficient computation has occurred. Unlike other cocktail techniques, the swizzle explicitly runs until a visual termination condition is satisfied.
