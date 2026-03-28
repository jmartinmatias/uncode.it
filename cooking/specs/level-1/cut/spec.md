---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: split
---

# Cut — L1 Cooking Primitive

## Primitive
Reduce size and/or change form of an ingredient; creates surface area; controls texture and transformation rate.

## Role
Cutting is the first operation most recipes require. It determines surface area, which controls how quickly an ingredient cooks, browns, and releases flavor. It determines texture in the final dish. Uniform cuts ensure uniform cooking; inconsistent cuts produce some burned pieces alongside raw ones.

## Properties
- **Size reduction** — smaller pieces have more surface area; cook faster; release more flavor
- **Form change** — julienne vs. dice vs. mince produce different textures and cooking behavior
- **Uniformity requirement** — uneven cuts cook unevenly; consistency is a technical skill
- **Surface area creation** — every cut creates new surfaces for browning, flavor absorption, and extraction
- **Cell structure disruption** — cutting releases cell contents; alliums release sulfur compounds; herbs release aromatics

## Behavior
```
Given: an ingredient at an initial size and form
Apply: a cutting implement using a specified technique (dice, slice, julienne, chiffonade, mince)
Yield: ingredient at reduced size with specific form;
       increased surface area; prepared for the specified cooking technique
```

## Interactions
- **heat** — smaller cuts cook faster; large cuts require longer heat application
- **salt** — cut surfaces absorb salt faster; osmotic effect draws moisture from cut edges
- **saute** — requires uniform small cuts for even, fast browning
- **braise** — larger cuts suited for long low heat; size selected to survive cooking time
- **combine** — cut ingredients combined for specific textural and flavor mixing

## Failure Modes
- **Inconsistent size** — pieces cook at different rates; some done while others are raw
- **Wrong cut for technique** — thick slices in a quick sauté; fine mince in a braise that dissolves them
- **Dull knife** — crushing rather than cutting; cell damage; browning and texture degradation
- **Not cutting to intent** — not thinking about what the cut accomplishes in the dish

## Composes Into
- **mirepoix** — specific small dice of onion, celery, carrot; the aromatic base cut
- **saute** — requires appropriate uniform small cuts
- **salad** — cut creates the specific textures and portion sizes of a salad
- **all dish patterns** — every dish requires ingredients cut to appropriate form

## uncode.it Analog
**split** — Cut is the split primitive: it takes one thing and divides it into multiple parts. Just as split sends one input to multiple analyses, cut divides one ingredient into multiple pieces that can be processed simultaneously, increasing the surface area available for transformation.
