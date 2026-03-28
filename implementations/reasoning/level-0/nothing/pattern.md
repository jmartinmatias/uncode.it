---
reviewed: 2026-03-27
---

# Nothing — Reasoning Pattern

## Pattern
Explicitly represent the absence of information, evidence, or a conclusion rather than silently ignoring the gap.

## Structure
```
Given: [a question, query, or expectation]
Apply: [recognize that no answer, evidence, or value exists]
Yield: [an explicit marker of absence — not zero, not false, but genuinely nothing]
```

## When to Use
- When distinguishing "we looked and found nothing" from "we haven't looked"
- When a missing data point is itself informative (the dog that didn't bark)
- When "I don't know" is the honest and most useful answer
- When preventing null/absent values from silently corrupting downstream reasoning

## How It Works
1. Encounter a place where a value, answer, or conclusion is expected
2. Determine that no legitimate value exists (not zero, not empty, not false — truly absent)
3. Explicitly mark it as nothing rather than silently skipping or substituting
4. Handle the absence deliberately downstream rather than letting it propagate as confusion

## Example
A survey asks respondents about income. Some leave it blank. Nothing means: "This person chose not to answer." It is NOT the same as "$0 income" (that's a value) or "invalid response" (that's an error). Treating nothing as zero would skew your average. Treating it as an error would lose a valid data point. Nothing must remain nothing until explicitly handled.

## Failure Modes
- Conflating nothing with zero, false, or empty — these are all values, not absence
- Silently treating nothing as a default value, introducing invisible bias
- Failing to handle nothing at all, causing downstream errors or nonsensical results
- Over-using nothing as a way to avoid making decisions

## Composes With
- **guard**: Detect nothing in inputs and handle it before processing
- **fallback**: If the primary result is nothing, try an alternative
- **pair**: Pair(value, nothing) marks the end of a chain

## Antidote
**constant** — When nothing leaves a gap that must be filled, constant provides a deliberate default value.
