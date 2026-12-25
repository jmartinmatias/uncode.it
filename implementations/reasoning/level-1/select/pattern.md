---
reviewed: 2026-11-23
---

# Select — Reasoning Pattern

## Pattern
Match an input against multiple conditions and route to the first matching handler — a structured multi-way branch.

## Structure
```
Given: [an input + an ordered list of (condition, response) pairs + optional default]
Apply: [test conditions in order; execute the first match]
Yield: [the result of the matched handler]
```

## When to Use
- When a decision has more than two possible outcomes
- When building a decision table or routing logic
- When classifying inputs into categories and responding to each differently
- When if-then nesting becomes unreadable

## How It Works
1. Define an ordered list of cases, each with a condition and a response
2. Present the input to each condition in order
3. The first condition that matches wins — its response is executed
4. If no condition matches, use the default (or acknowledge that no case applies)
5. Order matters: more specific conditions should come before general ones

## Example
Responding to customer feedback. Case 1: If the message contains a safety issue, escalate immediately. Case 2: If it's a billing complaint, route to finance. Case 3: If it's a feature request, log it in the backlog. Case 4: If it's praise, share with the team. Default: acknowledge receipt and flag for review. Each message hits exactly one handler based on the first matching condition.

## Failure Modes
- Wrong ordering: a general case matching before a specific one, shadowing important branches
- Missing cases: inputs that match nothing and have no default — they disappear silently
- Overlapping conditions: unclear which should match first
- Too many cases: the decision table becomes as hard to understand as the problem it solves

## Composes With
- **is-type**: Use type classification as the condition for each case
- **guard**: Guard within each branch to validate before handling
- **pipe**: Select is a routing step within a pipeline
- **if-then**: If-then is the degenerate two-case version of select

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`select_*`) on a model; implementations are tested against them.
- **The first case that fits decides.** Order the cases with that in mind: put the specific before the general.
- **Once a case fits, stop.** Later cases are not weighed and the fallback is not consulted.
- **If nothing fits, the fallback decides; with no fallback there is no answer.** With a fallback there is always an answer.
- **A case that fits everything hides whatever comes after it**, the fallback included.
- **One case and a fallback is a plain if-then-else.**

## Antidote
**reduce** — When select creates too many branches, reduce asks whether the cases can be collapsed into a single accumulating rule.
