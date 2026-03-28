---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: compare
---

# Costing System — L6 Mixology System

## Primitive
Pour cost, recipe costing, menu pricing; ensures the bar program is financially sustainable.

## Role
The costing system is the financial feedback loop. It translates every ingredient, every cocktail, and every menu into numbers that tell the bar whether it is viable. Pour cost (the cost of the ingredients as a percentage of the selling price) is the primary metric. Industry standard is 18–25% pour cost for cocktails. Below 15% and you're undervaluing quality or overpricing. Above 30% and the program is unprofitable unless the volume compensates. The costing system is what connects the bartender's creativity to the business's survival.

## Properties
- **Pour cost formula** — (ingredient cost / selling price) × 100 = pour cost percentage
- **Recipe costing** — cost of every ingredient per unit (per oz, per dash, per garnish) multiplied by quantity in recipe
- **Menu pricing** — selling price = ingredient cost / target pour cost; adjust for market and competitive positioning
- **Waste factor** — pour cost calculated from theoretical yield must account for actual waste percentage
- **Overall bar cost** — weighted average pour cost across all cocktails; the bar-level financial metric

## Behavior
```
Given: a cocktail menu with complete specs and ingredient purchase costs
Apply: calculate ingredient cost per ounce; sum all ingredients per recipe; divide by selling price
Yield: pour cost percentage for each cocktail; identification of over-priced and under-priced items;
       menu pricing that achieves target overall bar pour cost
```

## Interactions
- **inventory-system** — inventory provides the unit cost data that costing requires
- **spec-system** — specs provide the precise ingredient quantities that costing multiplies
- **menu-design** — costing validates that menu items are financially viable before going live
- **batch-program** — batching reduces labor cost; costing must account for labor as well as ingredient cost

## Failure Modes
- **Theoretical vs. actual gap** — costing based on theory; actual waste not tracked; real pour cost unknown
- **Ignoring labor cost** — cocktails with high labor content cost more than ingredient cost reflects
- **Outdated unit costs** — costing based on last year's prices; inflation makes numbers wrong
- **No regular review** — menu items drifting out of target pour cost as ingredient prices change

## Composes Into
- **bar-operations** — costing is the financial layer of bar management
- **menu-design** — costing validates and prices the menu
- **inventory-system** — costing and inventory are inseparable; one is meaningless without the other

## uncode.it Analog
**compare** — The costing system is the compare operation at financial scale: it takes the actual cost (ingredient cost) and compares it against the reference (target pour cost percentage), producing a result (over target, at target, under target) that triggers action. Just as compare evaluates a value against a reference to determine a relationship, costing evaluates every cocktail's economics against the target to determine whether the program is viable.
