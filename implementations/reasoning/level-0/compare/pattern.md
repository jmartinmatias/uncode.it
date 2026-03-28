---
reviewed: 2026-03-27
---

# Compare — Reasoning Pattern

## Pattern
Determine the relative ordering or ranking of two options, claims, or pieces of evidence.

## Structure
```
Given: [two items to evaluate]
Apply: [determine which ranks higher on a defined criterion]
Yield: [an ordering: first is better, they are equal, or second is better]
```

## When to Use
- When choosing between two alternatives and you need a clear ranking
- When prioritizing a list by repeatedly comparing pairs
- When evaluating whether a change is an improvement over the current state
- When defining "better" requires making the comparison criterion explicit

## How It Works
1. Define the criterion for comparison (cost, risk, impact, clarity, etc.)
2. Evaluate both items against that criterion
3. Return the ordering: A < B, A = B, or A > B
4. The comparison must be consistent and transitive

## Example
Two job candidates: Alice and Bob. Criterion: relevant experience. Alice has 5 years in the exact domain; Bob has 8 years in an adjacent field. Comparing on this criterion: Alice ranks higher for domain relevance, Bob for breadth. The comparison forces you to realize your criterion needs to be more specific — and that's the insight.

## Failure Modes
- Comparing on undefined or shifting criteria (moving the goalposts mid-comparison)
- Intransitive comparisons: A > B, B > C, but C > A — signals a flawed criterion
- Comparing incommensurables: forcing a ranking between things that differ on orthogonal dimensions
- Anchoring on the first comparison and letting it bias subsequent ones

## Composes With
- **reduce**: Repeated comparison across a collection yields a ranking or selection of the best
- **sort (via map)**: Compare is the primitive underneath any ordering operation
- **select**: Use comparisons as case conditions for branching

## Antidote
**merge** — When comparison creates false dichotomies ("A or B"), merge asks whether you can combine the best of both.
