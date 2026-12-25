---
reviewed: 2026-11-23
---

# If-Then — Reasoning Pattern

## Pattern
Branch your reasoning based on a condition: if the condition holds, follow one path; otherwise, follow another.

## Structure
```
Given: [an input + a condition + two reasoning paths]
Apply: [evaluate the condition; follow the matching path]
Yield: [the result of whichever path was taken]
```

## When to Use
- When the appropriate action depends on a testable condition
- When you need to handle the normal case and the exceptional case differently
- When creating decision rules: "If X, then do Y; otherwise, do Z"
- When adaptive behavior is required rather than a one-size-fits-all approach

## How It Works
1. Define the condition (predicate) that determines which branch to take
2. Define the "then" path — what to do if the condition is true
3. Optionally define the "else" path — what to do if the condition is false
4. Evaluate the condition against the input
5. Follow exactly one path and return its result

## Example
Managing a project timeline: If the team is ahead of schedule, then invest time in quality improvements and technical debt. If the team is behind schedule, then cut scope to the minimum viable deliverables. The condition (ahead or behind) is checked. Exactly one branch executes. The decision is explicit and reversible — next sprint, the condition may evaluate differently.

## Failure Modes
- Fuzzy conditions: "If things are going well" — define what "well" means precisely
- Missing the else branch: not planning for what happens when the condition is false
- Nested if-thens creating spaghetti logic — prefer select for multiple branches
- Evaluating the condition based on how you want it to turn out rather than how it actually is

## Composes With
- **guard**: Guard validates preconditions; if-then routes based on them
- **pipe**: If-then is a branching step inside a pipeline
- **select**: When you have more than two branches, select generalizes if-then
- **constant**: Use constant as the else-branch for a fixed default

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`ifThen_*`) on a model; implementations are tested against them.
- **The condition is judged once, and only the chosen path is followed.** The other path costs nothing and changes nothing.
- **If both paths lead to the same thing, the condition does not matter.** Drop it.
- **Turning the condition round swaps the paths.** Nothing else changes.
- **Asking the same question again further down adds nothing.**
- **With no "otherwise", a failed condition means no answer.** Say what "no answer" means before relying on it.
- **A chain of if, else-if, else is a list of cases with a fallback**: the first that fits decides.

## Antidote
**select** — When if-then's binary branching oversimplifies a multi-faceted situation, select provides many branches for many conditions.
