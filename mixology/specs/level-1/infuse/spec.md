---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: retry
---

# Infuse — L1 Mixology Primitive

## Primitive
Steep an ingredient in a liquid over time to transfer flavor compounds; the time-based extraction operation.

## Role
Infusion is the patient operation. It is the technique for when the flavor you want exists in a solid or semi-solid ingredient that cannot simply be squeezed, muddled, or expressed. Tea into hot water, jalapeño into tequila, vanilla bean into vodka, hibiscus into syrup base — all are infusions. Each hour of contact adds flavor; the infusion terminates when the target flavor concentration is reached. Under-infusion is weak; over-infusion extracts unwanted bitter or astringent compounds.

## Properties
- **Solvent** — spirit (alcohol extracts fat-soluble and alcohol-soluble compounds), water (water-soluble compounds), syrup (sugar + water)
- **Contact time** — minutes (fresh herbs in simple syrup) to weeks (vanilla in vodka); determined by ingredient and desired concentration
- **Temperature** — cold infusion (slow, delicate flavors) vs. warm infusion (fast, can mute delicate aromatics) vs. sous vide (precise, accelerated)
- **Ratio** — ingredient-to-solvent ratio determines final concentration; more ingredient = more flavor per unit time
- **Termination** — taste-based or time-based; strain when target flavor is achieved

## Behavior
```
Given: a flavor-containing ingredient and a liquid solvent (spirit, water, or syrup)
Apply: combine ingredient and solvent in appropriate ratio; maintain at specified
       temperature for specified time; taste periodically
Yield: solvent with transferred flavor compounds; ingredient's flavor now in liquid form;
       ready to use as cocktail modifier after straining
```

## Interactions
- **spirit** — high-proof spirits extract efficiently; alcohol extracts both water-soluble and alcohol-soluble compounds
- **sugar** — warm syrup infusion extracts flavor quickly and preserves it in sugar matrix
- **temperature** — heat accelerates extraction; cold produces more delicate, selective extraction
- **strain** — terminates infusion and removes solid ingredient; double-strain for clarity

## Failure Modes
- **Over-infusion** — bitter, astringent compounds extracted; tannins in tea, capsaicin excess in chile
- **Under-infusion** — weak flavor that reads as "flavored water" rather than genuine flavored spirit
- **Wrong solvent** — fat-soluble compounds in water; the flavor doesn't transfer
- **Contamination** — infusing in an unclean vessel or with off-quality ingredients; off-flavors amplified

## Composes Into
- **tincture** — high-proof infusion used in small quantities as a modifier
- **shrub** — vinegar + fruit infusion as a cocktail acid component
- **fat-washing** — infusion technique applied with fat as solvent
- **batch** — infused syrups and spirits as building blocks for pre-batched programs

## uncode.it Analog
**retry** — Infuse is the retry primitive: it applies the extraction operation repeatedly over time, each iteration drawing more flavor from the ingredient into the solvent. Like a retry loop that succeeds when a condition is met, infusion continues until the target flavor level is reached. Too few retries (under-infusion) and the operation hasn't succeeded; too many (over-infusion) and it has overshot and extracted unwanted compounds. The termination condition is sensory: taste until correct.
