---
reviewed: 2026-03-27
---

# Is-Type — Reasoning Pattern

## Pattern
Classify what kind of thing you're dealing with before deciding how to handle it.

## Structure
```
Given: [an input whose nature is uncertain]
Apply: [determine its category or type]
Yield: [a classification that dictates appropriate handling]
```

## When to Use
- When the appropriate response depends on the kind of input ("Is this a fact, opinion, or hypothesis?")
- When triaging: different types of problems require different solution approaches
- When validating: ensuring you're working with the right kind of input before proceeding
- When someone presents information and you need to determine its epistemic status

## How It Works
1. Examine the input without assuming its type
2. Check against known categories: Is it a question? A claim? An emotion? A data point?
3. Assign the type based on the best fit
4. Route to the appropriate handling for that type

## Example
In a meeting, someone says: "We lost 15% of users last month." Before responding, classify: Is this a verified fact, an estimate, or an opinion? If it's a verified metric, you respond with analysis. If it's an estimate, you ask about methodology. If it's an impression, you ask for data. The type determines the response.

## Failure Modes
- Misclassifying: treating an opinion as a fact, or a hypothesis as a conclusion
- Over-classifying: creating so many types that classification becomes the whole activity
- Assuming type based on source rather than content ("She's from finance, so it must be a number")
- Rigid typing: some inputs are genuinely ambiguous and resist clean classification

## Composes With
- **select**: After typing, select the appropriate handler for each type
- **guard**: Type-check as a precondition before processing
- **filter**: Keep only inputs of a specific type

## Antidote
**merge** — When type classification creates silos that prevent cross-category thinking, merge combines insights across types.
