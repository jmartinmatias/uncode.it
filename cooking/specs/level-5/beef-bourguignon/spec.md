---
reviewed: 2026-03-28
level: L5
type: dish
uncode_analog: pipe
---

# Beef-Bourguignon — L5 Cooking Primitive

## Primitive
Braised beef + red wine + lardons + mushrooms + pearl onions; the classic French braise template; a dish that demonstrates the full power of long cooking.

## Role
Beef bourguignon is the canonical braise and one of the most studied dishes in Western cooking. It demonstrates every braise principle: the importance of drying and browning meat before braising, the function of wine as an acid-rich braising liquid, the collagen conversion that makes cheap cuts elegant, and the separate preparation of garnishes that maintains their textural integrity in the final dish.

## Properties
- **Cheap cut requirement** — chuck or short rib; collagen-rich; rewards the technique that lean cuts would not
- **Wine as acid** — red wine provides acid that tenderizes and flavors; also defines the color and sauce character
- **Lardons** — blanched and sautéed pancetta/bacon; added back for saltiness and smoky depth
- **Separate garnish preparation** — pearl onions and mushrooms cooked separately, added at the end; maintains texture
- **Marination optional** — traditional recipe marinates overnight; modern cooks often skip to browning

## Behavior
```
Given: beef chuck; red wine; lardons; pearl onions; mushrooms; mirepoix; stock; herbs
Apply: brown beef in batches; soften mirepoix; add wine + stock; braise 3h;
       separately cook lardons, onions, mushrooms; combine; reduce sauce; serve
Yield: fork-tender beef in a rich, wine-dark sauce;
       intact pearl onions and mushrooms maintaining distinct texture;
       lardons for salt and smoke throughout
```

## Interactions
- **braise** — the primary technique; this dish is the canonical braise implementation
- **reduce** — braising liquid reduced to coating sauce after protein is removed
- **wine** — the acidic liquid that defines the sauce; quality wine produces better sauce
- **time** — minimum 3 hours; collagen conversion essential
- **mirepoix** — the aromatic base that is strained out before serving

## Failure Modes
- **Not browning meat** — grey stewed beef; no Maillard flavor; flat dish
- **Wrong cut** — lean beef overcooks and dries; collagen-rich cuts are required
- **Adding garnishes too early** — mushrooms dissolve; pearl onions become mush
- **Insufficient time** — collagen not converted; tough meat in good sauce

## Composes Into
- **classical French cuisine** — the canonical domestic French cook's reference dish
- **template for all red wine braises** — same technique applied to lamb, duck, short ribs
- **the one-pot dinner party dish** — makes ahead, improves overnight, serves elegantly

## uncode.it Analog
**pipe** — Beef bourguignon is the pipe pattern: an ordered sequence of transformations where each stage (browning → braising → garnish preparation → sauce reduction → assembly) feeds into the next, and the final result is the product of all stages executed in order.
