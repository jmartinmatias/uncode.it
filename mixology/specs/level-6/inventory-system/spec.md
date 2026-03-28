---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: state
---

# Inventory System — L6 Mixology System

## Primitive
Par levels, ordering, waste tracking; the operational foundation that ensures ingredients are available when needed.

## Role
The inventory system is the bar's state management layer. Every bottle, every citrus, every syrup has a par level — a minimum quantity below which a reorder must be triggered. The inventory system tracks current state (what is on hand), compares it against the par (what should be on hand), and generates orders to close the gap. Without this system, bars run out of key ingredients mid-service, over-order expensive items that sit on shelves, and cannot accurately calculate their pour costs.

## Properties
- **Par levels** — minimum quantity on hand for each ingredient; set based on usage rate and delivery frequency
- **Ordering schedule** — regular order schedule; typically 2–3 times per week for perishables; weekly for spirits
- **Waste tracking** — spillage, comping, and breakage logged; waste is a significant cost center
- **Physical inventory** — regular physical count to reconcile with theoretical usage
- **FIFO** — first in, first out; older bottles used before newer ones; prevents waste

## Behavior
```
Given: a running bar program with a defined menu and projected volume
Apply: set par levels based on usage data; count inventory regularly;
       compare actual to par; order to restore par levels; track waste
Yield: bar where no ingredient runs out mid-service; over-ordering is minimized;
       waste is quantified and managed; purchasing is predictable
```

## Interactions
- **costing-system** — inventory feeds cost calculations; variance between theoretical and actual is the cost data
- **menu-design** — menu determines which ingredients require inventory management
- **batch-program** — batch programs consume large quantities; inventory must account for batch usage separately
- **mise-en-place** — daily mise en place surfaces inventory needs; the feedback loop

## Failure Modes
- **No par levels** — ordering by feeling; regular stockouts and over-orders
- **Not tracking waste** — unquantified waste; impossible to control what isn't measured
- **Infrequent physical inventory** — theoretical and actual drift; costing becomes unreliable
- **Wrong unit of measurement** — ordering bottles when recipe costing uses ounces; conversion errors

## Composes Into
- **costing-system** — inventory data is the raw material for cost analysis
- **bar-operations** — inventory system is the operational backbone of procurement

## uncode.it Analog
**state** — The inventory system is the state management system: it tracks the mutable state of the bar's physical ingredients over time. Just as a state container holds the current value of application state and provides mechanisms to read and update it, the inventory system holds the current quantity of each ingredient, provides a mechanism to compare against par (the expected state), and generates actions (orders) to restore state to the expected value.
