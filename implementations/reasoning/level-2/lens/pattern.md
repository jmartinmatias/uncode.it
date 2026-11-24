---
reviewed: 2026-11-24
---

# Lens — Reasoning Pattern

## Pattern
Focusing on a specific aspect of a complex situation without losing the whole — a composable way to zoom in, reason locally, and zoom back out.

## Structure
```
Given: A complex, multi-layered situation or structure
Apply: Define a precise focus (getter) and a way to update that focus without disturbing the rest (setter)
Yield: Targeted insight or modification of one aspect while preserving the whole
```

## When to Use
- When a problem is too complex to reason about all at once
- When you need to update one aspect of a situation without side effects on others
- When you want to compose multiple levels of focus (zoom into a zoom)
- When different people need to reason about different parts of the same structure

## How It Works
1. Define the lens: what specific aspect are you focusing on? (the getter)
2. Read through the lens: extract just that aspect from the complex whole
3. Reason locally: think about only the focused aspect
4. Write through the lens: update that aspect and reconstitute the whole, keeping everything else intact
5. Compose lenses: chain focuses to drill into nested complexity — organization > department > team > person

## Example
A company is evaluating its overall health. The full picture includes finances, culture, product, market position, and talent.

- **Finance lens:** Focus only on revenue, margins, and burn rate. Conclude: "Finances are healthy — 18 months of runway."
- **Culture lens:** Focus only on employee satisfaction, turnover, and values alignment. Conclude: "Culture is degrading — turnover up 40%."
- **Modify through the culture lens:** Propose changes to culture (new retention programs) without touching the financial model, product roadmap, or market strategy. The rest of the company picture stays intact.
- **Compose lenses:** Culture > Engineering-team > Senior-engineers. Now you're focused on senior engineering retention specifically, within the culture context, within the company.

## Failure Modes
- Losing the whole: becoming so focused on one aspect that you forget the larger context
- Wrong lens: focusing on the wrong aspect of the situation (precisely analyzing the irrelevant)
- Stale lens: the overall structure changed but your lens still points to the old shape
- Over-decomposition: creating a lens for every tiny detail, losing the benefit of holistic thinking

## Composes With
- **Map** — Apply a transformation through the lens to the focused value
- **Pipe** — Chain lens operations: focus, transform, refocus, transform
- **Option** — The focused value might not exist (lens into a possibly-missing field)
- **Store** — Use lenses to read and write specific parts of a shared state

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`lens_*`) about a model; implementations are tested against them.
- **What you put in is what you see when you look again.** If it is not, you are not looking at the part you changed.
- **Putting back what was there changes nothing.**
- **The last change wins.**
- **Focus within focus keeps all three.** Zooming in twice is as trustworthy as zooming in once.
- **Changing one part leaves the other parts as they were.**
- **Pointing at a place that does not exist changes nothing**, and you will not read back what you tried to put there.

## Antidote
Lenses are for when the whole is too complex to modify safely at once. But some situations require gestalt reasoning — seeing how all aspects interact. If you only ever look through lenses, you miss emergent properties that exist only at the whole-system level. Periodically step back and look without the lens.
