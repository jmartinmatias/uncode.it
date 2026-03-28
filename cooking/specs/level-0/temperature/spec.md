---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Temperature — L0 Cooking Primitive

## Primitive
The quantity of heat; determines physical state, transformation rate, and the type of chemical reaction that occurs in cooking.

## Role
Temperature is not the same as heat. Heat is the energy agent; temperature is the measurement of that energy. Temperature determines which transformations are possible: proteins denature above specific temperatures, Maillard reaction begins at 140°C, sugars caramelize at 160-180°C, water boils at 100°C. Temperature thresholds are the control gates of culinary transformation.

## Properties
- **Physical state determinant** — water is solid below 0°C, liquid 0-100°C, gas above 100°C
- **Reaction threshold** — different transformations trigger at different temperature thresholds
- **Rate control** — higher temperature = faster reaction rate; double temperature approximately doubles reaction speed
- **Relative not absolute** — "hot" and "cold" are always relative to the transformation being discussed
- **Gradient** — temperature varies throughout a cooking ingredient; surface vs. core is always different

## Behavior
```
Given: an ingredient at a starting temperature
Apply: heat source until a target temperature is reached
Yield: ingredient at a state determined by temperature threshold crossed;
       Maillard above 140°C; protein denaturation above ~60°C for most;
       caramelization above 160°C; water boiling at 100°C
```

## Interactions
- **heat** — heat is the energy; temperature is what results; applying heat raises temperature
- **time** — temperature × time = total energy input; both variables determine outcome
- **fat** — fat's smoke point is a temperature threshold; different fats have different limits
- **sensory-eval** — visual and tactile cues allow experienced cooks to estimate temperature without instruments
- **change** — temperature crossing a threshold triggers the change event

## Failure Modes
- **Wrong temperature for technique** — sautéing at too-low temperature produces steaming instead of browning
- **Not accounting for carry-over** — food continues to cook after removed from heat; internal temperature rises
- **Assuming temperature uniformity** — surface of meat can be 180°C while interior is 40°C
- **Ignoring fat smoke points** — overheating fat produces bitter, unhealthy compounds

## Composes Into
- **all techniques** — every technique specifies a temperature range as part of its contract
- **pastry** — precise temperature control determines fat behavior in laminated doughs
- **caramelize** — temperature crossing 160°C threshold triggers caramelization reaction
- **sous vide** — precise temperature control over long time for exact protein denaturation

## uncode.it Analog
**compare** — Temperature is the compare primitive: it is always relative, never absolute. A temperature only matters in relation to a threshold. Just as compare produces meaning only in relation (greater than, equal to, less than), temperature produces culinary meaning only in relation to the specific threshold that triggers a transformation.
