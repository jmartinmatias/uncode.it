---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: modifier
---

# Adjunct — L0 Brewing Primitive

## Primitive
Any fermentable or flavor addition beyond the four core ingredients (water, malt, hops, yeast); extends, lightens, flavors, or otherwise modifies the base beer.

## Role
Adjunct is the modifier primitive of brewing. In German Reinheitsgebot tradition, adjuncts are forbidden; in Belgian and American craft brewing, they are celebrated creative tools. Adjuncts can be fermentable (corn, rice, oats, wheat, honey, fruit) or non-fermentable flavor additions (coriander, orange peel, lactose, vanilla). Corn and rice produce lighter body and color; oats add silky mouthfeel; fruit provides fermentable sugar plus flavor; spices add complexity without fermentability. Every adjunct changes the base beer — sometimes subtly, sometimes dramatically. The decision to use adjuncts and which ones is a direct expression of brewing philosophy.

## Properties
- **Fermentable adjuncts** — contribute sugar; affect OG, ABV, and body (corn, rice, honey, sugar, fruit)
- **Non-fermentable adjuncts** — add flavor, body, or mouthfeel without adding alcohol (lactose, oats, spices)
- **Grain adjuncts** — wheat, oats, rye, corn, rice; each has specific flavor and processing requirements
- **Botanical adjuncts** — hops alternative or complement; gruit herbs, spices, citrus peel, flowers
- **Reinheitsgebot forbidden** — traditional German purity law (1516) prohibits any adjunct
- **Unmalted grain** — requires mash or cereal cook step if not converting via base malt enzymes

## Behavior
```
Given: base recipe with defined grain bill, hops, and yeast
Apply: adjunct addition at appropriate process point (mash, boil, fermentation, conditioning)
Yield: modified beer with adjunct's characteristic contributions —
       lighter body (corn/rice), silkier texture (oats), added flavor complexity (spices/fruit),
       or higher alcohol with lighter character (simple sugars)
```

## Interactions
- **malt** — adjuncts modify or extend the malt base; ratio matters
- **yeast** — fermentable adjuncts increase substrate for yeast; pure sugars require added yeast nutrients
- **boil** — spice and botanical additions are often timed late in boil or at flameout like hops
- **recipe** — adjuncts are embedded in the recipe as explicit modifications to the base formula

## Failure Modes
- **Unbalanced adjunct ratio** — too much corn sugar; thin, harsh; too many oats; gummy, sticky body
- **Off-flavor from adjunct** — stale spices; over-hopped fruit; wrong fruit acid addition (pre-fermentation vs. post)
- **Husky grain without proper preparation** — unmalted wheat or oat husks cause stuck sparge or tannin extraction
- **Ignoring fermentability** — treating lactose as fermentable; expecting sweetness but then it's absent (or vice versa)

## Composes Into
- **grain-bill** — grain adjuncts are part of the grain bill
- **recipe** — adjuncts are explicit recipe components
- **seasonal-brewing** — fruit and botanical adjuncts are often seasonal

## uncode.it Analog
**modifier** — Adjunct is the `modifier` primitive: it changes the behavior of the base without replacing it. Like a `modifier` that wraps or extends an existing function, an adjunct does not replace malt, hops, or yeast — it modifies what they produce, extending, lightening, or flavoring the base within the constraints the brewer defines.
