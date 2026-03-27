---
reviewed: 2026-03-27
---

# Pair — Reasoning Pattern

## Pattern
Bind two related pieces of information together as a single unit that preserves their relationship.

## Structure
```
Given: [two related values, concepts, or observations]
Apply: [link them as an explicit pair]
Yield: [a single unit containing both, with their relationship preserved]
```

## When to Use
- When two things are meaningless alone but informative together (cause-effect, question-answer, claim-evidence)
- When building structured arguments from linked premises
- When key-value associations need to be explicit
- When you want to track both a conclusion AND its justification

## How It Works
1. Identify two items that belong together
2. Bind them as a pair: (first, second)
3. The pair is now a single unit that can be passed around, stored, or processed
4. Access either element when needed, but they travel together

## Example
A doctor pairs (symptom, possible cause): (persistent cough, acid reflux). This pair is a hypothesis unit. It can be tested, compared with other pairs like (persistent cough, asthma), or accumulated into a differential diagnosis. The pairing makes the relationship between observation and explanation explicit and portable.

## Failure Modes
- Pairing things that aren't actually related, creating false associations
- Losing track of which element is first and which is second (key vs. value confusion)
- Nesting pairs so deeply they become unreadable
- Using pairs when a richer structure (with named fields) would be clearer

## Composes With
- **map**: Transform one element of each pair while preserving the other
- **filter**: Keep pairs that meet a criterion on either element
- **nothing**: Pair with nothing marks the end of a chain (like the last link in a list)
- **split**: Generates pairs naturally — one input, two perspectives

## Antidote
**reduce** — When you've accumulated many pairs, reduce synthesizes them into a single coherent conclusion rather than leaving them as a collection of fragments.
