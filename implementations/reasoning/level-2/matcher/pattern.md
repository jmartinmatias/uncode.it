---
reviewed: 2026-11-24
---

# Matcher — Reasoning Pattern

## Pattern
Pattern matching — classifying an observation into the right category and responding accordingly, replacing chains of if/else reasoning.

## Structure
```
Given: An observation, input, or situation that could fall into several categories
Apply: Match it against a series of patterns; the first match determines the response
Yield: A clear, exhaustive classification with a specific action for each case
```

## When to Use
- When a situation could be one of several distinct types and each needs different handling
- When if/else chains become long and tangled
- When you want to ensure every possible case is covered (exhaustiveness)
- When you need to destructure a complex input and extract relevant parts

## How It Works
1. Enumerate the possible patterns: what shapes could this input take?
2. Order them: first match wins, so put specific patterns before general ones
3. For each pattern, define the response: what do you do when this matches?
4. Include a default case: what happens if nothing matches?
5. Verify exhaustiveness: have you covered every possibility?

## Example
A customer contacts support. You pattern-match their issue:

- **case(billing_dispute):** Route to finance team with payment history
- **case(technical_bug):** Route to engineering with reproduction steps
- **case(feature_request):** Log in the product backlog, send acknowledgment
- **case(account_locked):** Check security flags; if clean, unlock immediately
- **case(complaint_about_service):** Escalate to customer success manager
- **default:** Ask clarifying questions to determine which case applies

Without matcher-thinking, you'd have a tangled decision tree: "Is it about billing? No. Is it technical? Sort of. Is it a bug or a feature request? Both." The matcher forces clean categories.

## Failure Modes
- Non-exhaustive matching: missing a case and having no default, so some inputs fall through
- Overlapping patterns: multiple patterns match and the order-dependence creates subtle errors
- Over-matching: creating so many specific patterns that the system becomes brittle
- Wrong destructuring: matching the right pattern but extracting the wrong information from it

## Composes With
- **Result** — Match on Ok vs Err to handle success and failure cases
- **Option** — Match on Some vs None to handle presence and absence
- **Router** — Matchers are the engine inside routers: match the input, dispatch to handler
- **Guard** — Guards are simple matchers with a boolean predicate
- **State machine** — Match current state + event to determine the next state

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`matcher_*`) about a model; implementations are tested against them.
- **The first case that fits decides.** Order is part of the meaning.
- **A case that an earlier case already covers never decides.** If it matters, it is in the wrong place.
- **Adding cases at the end cannot change answers already given.** It only catches what fell through.
- **The fallback is used only when nothing fits.**
- **No fallback and nothing fits is an error, not an answer.**

## Antidote
Pattern matching works when categories are discrete and well-defined. When reality is fuzzy, continuous, or multi-dimensional, forcing discrete patterns creates false precision. A patient might have symptoms matching three different conditions simultaneously — matching to a single pattern loses critical information. Use scoring or weighted reasoning instead.
