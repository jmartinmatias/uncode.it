---
reviewed: 2026-03-27
---

# Merge — Reasoning Pattern

## Pattern
Combine two or more bodies of knowledge, plans, or perspectives into a unified whole, preserving what each contributes.

## Structure
```
Given: [two or more bodies of information]
Apply: [integrate them, resolving conflicts where they overlap]
Yield: [a unified body that incorporates the best of all inputs]
```

## When to Use
- When two teams have been working independently and need to align
- When integrating new evidence with existing beliefs
- When combining complementary perspectives into a richer understanding
- When reconciling conflicting information by deciding which source wins

## How It Works
1. Identify the distinct bodies of information to merge
2. Where they don't overlap, include both
3. Where they conflict, apply a resolution rule (most recent wins, most reliable wins, etc.)
4. The result is richer than any single input but coherent as a whole
5. No input is mutated — the merge produces a new combined result

## Example
Two researchers study the same phenomenon independently. Researcher A focuses on quantitative data; Researcher B on qualitative interviews. Merging their findings: where both agree, confidence increases. Where the quantitative data shows a trend the interviews explain, the merge creates a richer narrative than either alone. Where they conflict, the merge notes the tension and flags it for further study.

## Failure Modes
- Merging incompatible types of information without noticing the mismatch
- Silently dropping one input's contributions during conflict resolution
- Merging without a clear conflict-resolution rule, producing inconsistency
- Confusing merge with averaging: merge should preserve distinctiveness where possible

## Composes With
- **reduce**: Merge is the combining operation used within reduce to accumulate
- **split**: After splitting and analyzing, merge reassembles the results (like join, but deeper)
- **clone**: Clone before merging to preserve the original inputs for reference
- **compare**: Compare inputs before merging to understand where they agree and diverge

## Antidote
**filter** — When merging creates an overwhelming blob of combined information, filter extracts only what's relevant from the merged result.
