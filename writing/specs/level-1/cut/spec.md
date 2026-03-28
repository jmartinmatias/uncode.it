---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Cut — L1 Copywriting Primitive

## Primitive
The operation of removing elements that do not increase conversion probability; the editing discipline that makes copy shorter and more powerful simultaneously.

## Role
Cut is editing applied through the lens of conversion. Every element in copy is either moving the reader toward the action or consuming their attention without advancing them. Cut removes the latter. The discipline of cut is counter-intuitive: removing words makes copy stronger, not weaker. Copy bloat is the most common quality failure in copy. The writer who cannot cut is the writer whose copy buries its best lines and fatigues its readers before they arrive at the cta.

## Properties
- **Conversion-criterioned** — the test for every element: does removing this increase or decrease conversion probability?
- **Relentless** — every word, sentence, and section is subject to cut
- **Clarity-producing** — cut reveals the essential; what remains after cutting is the argument in its strongest form

## Behavior
```
For each element in copy:
  If element.conversion_contribution == 0: remove
  If element.conversion_contribution < 0: remove with urgency
  If element.conversion_contribution > 0: keep
→ remaining copy is leaner and more powerful
```

## Interactions
- Composes with: `rewrite` — cut followed by rewrite produces the tightest possible copy
- Composes with: `voice` — cutting must preserve voice; ruthless cutting that destroys voice is over-cutting
- Composes with: `specificity` — cut often replaces vague long explanations with specific short ones

## Failure Modes
- **Under-cutting** — failing to remove elements that add length without adding persuasion
- **Over-cutting** — removing elements that build trust, context, or emotional resonance that the copywriter can't easily measure
- **Voice destruction** — cutting so aggressively that the voice disappears and the copy sounds mechanical

## Composes Into
- `rewrite` — cut is the first phase of a rewrite
- `specificity` — cutting replaces general with specific
- `how-to-rewrite-weak-copy` — cut is the primary tool in the rewrite process

## uncode.it Analog
**filter** — Cut is the filter operation: it evaluates each element against a predicate (does this increase conversion probability?) and removes elements that return false. Just as `filter` produces a smaller, more focused collection, cut produces shorter, more powerful copy.
