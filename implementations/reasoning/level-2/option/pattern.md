---
reviewed: 2026-11-24
---

# Option — Reasoning Pattern

## Pattern
Maybe-reasoning: explicitly acknowledging that something might not exist rather than assuming it does.

## Structure
```
Given: A question or lookup where the answer may or may not exist
Apply: Represent the outcome as either Something or Nothing — never as a guess
Yield: A conclusion that honestly encodes presence or absence
```

## When to Use
- When retrieving information that may be missing (memory, knowledge, data)
- When a question has a legitimate "I don't know" answer
- When you need to distinguish between "the value is nothing" and "there is no value"
- When chaining lookups where any step might come up empty

## How It Works
1. Attempt to retrieve or derive the needed information
2. If found, wrap it as Some(conclusion) — you have something concrete
3. If not found, acknowledge None — don't fabricate or assume
4. When chaining: if any step yields None, the whole chain yields None without wasted effort
5. Provide a fallback only when you have a justified default

## Example
You're asked: "What was the conclusion from last Tuesday's meeting about the budget?"

- **Without option-thinking:** You guess or confabulate a plausible answer.
- **With option-thinking:** You check your memory. If you recall it, you give Some("they approved the Q3 budget with a 5% cut"). If not, you give None — "I don't have that information" — and offer to help find it rather than fabricating.

When chaining: "What did the VP of Engineering say about the budget decision?" First, do you know who the VP of Engineering is? (Some/None). Then, do you know what they said? (Some/None). If either step is None, the honest answer is None.

## Failure Modes
- Treating absence as zero or empty string instead of genuine absence
- Guessing to fill the gap when the honest answer is "I don't know"
- Failing to propagate uncertainty — acting certain downstream when a key input was missing
- Over-applying: treating every question as uncertain when you actually do have the answer

## Composes With
- **Result** — Option says "maybe it exists"; Result says "it worked or here's why it failed." Combine for "maybe a value, or a specific reason it's missing."
- **Filter** — Filtering can turn Some into None when the value doesn't meet criteria
- **Map** — Transform what's inside the Some without worrying about the None case
- **Pipe** — Chain optional lookups in sequence, short-circuiting on first None

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`option_*`) about a model; every implementation is tested against them.
- **Something is there or it is not. Say which, before using it.**
- **Once a step finds nothing, do none of the later steps.** Nothing stays nothing.
- **"Empty" and "missing" are different.** An empty text, a zero and a deliberate "no value" are answers. Only the absence of an answer is nothing.
- **Filtering never changes a value.** It keeps it or drops it.
- **How you group the steps does not change the outcome.**
- **Reading the value out with a default must not hide which case you were in** when that matters: use the two-way form instead.

## Antidote
When you find yourself saying "None" too often, ask whether the problem is actually that you need to go find the answer (fetcher pattern) rather than accept its absence. Option is for honest absence, not lazy avoidance.
