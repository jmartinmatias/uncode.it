---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: reduce
---

# Reduce — L1 Cooking Primitive

## Primitive
Concentrate a liquid by evaporating water; intensify flavor, thicken texture, and increase viscosity.

## Role
Reduce is the concentration operation. A thin stock becomes a sauce nappe by reduction. Wine's harsh alcohol burns off and its flavor concentrates. A braise's liquid becomes a coating sauce by reduction. Reduction doesn't add ingredients — it removes water, intensifying what's already present.

## Properties
- **Water removal** — evaporation of water concentrates all dissolved solids (flavor, sugar, salt, gelatin)
- **Flavor intensification** — same flavor compounds in less water = more intense flavor per unit volume
- **Viscosity increase** — collagen/gelatin concentration thickens; sugar concentration creates syrup
- **Salt concentration** — salt does not evaporate; over-reducing a salted liquid makes it oversalty
- **Heat requirement** — simmering or boiling; temperature above water's boiling point accelerates evaporation

## Behavior
```
Given: a liquid with dissolved flavor compounds and excess water
Apply: sustained heat at or above simmer; uncovered to allow steam to escape
Yield: reduced liquid with intensified flavor, increased viscosity,
       and concentrated seasoning; volume reduced by target percentage
```

## Interactions
- **stock** — reduction of stock produces sauce; sauce is reduced stock
- **season** — reduced liquid becomes more salty; re-taste after reduction before adding more salt
- **heat** — sustained heat drives evaporation; higher heat = faster reduction but more risk of burning
- **sauce** — nearly all classical sauces involve reduction as a primary technique
- **time** — reduction takes time; the cook cannot rush it without burning the solids

## Failure Modes
- **Over-reduction** — liquid evaporates completely; sugars burn; salt becomes overwhelming
- **Seasoning before reducing** — salt concentrates; dish becomes over-salted as liquid reduces
- **Reducing covered** — steam recondenses back into liquid; no net reduction occurs
- **Reducing at too-high heat** — bottom burns before bulk reduces; scorched flavor contaminates

## Composes Into
- **sauce** — reduced stock with aromatics and finishing fat
- **braise finish** — braising liquid reduced to coating sauce
- **caramel** — extreme sugar reduction
- **glaze** — high-reduction concentrated liquid used to coat proteins or vegetables

## uncode.it Analog
**reduce** — Reduce is directly the reduce primitive: it folds a collection (liquid with many dissolved components) into a single more concentrated value by accumulating through a combining function (evaporation). The fold accumulates essence by removing what is unnecessary (water), leaving only the distilled whole.
