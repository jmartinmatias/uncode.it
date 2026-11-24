---
reviewed: 2026-11-24
---

# Transformer — Reasoning Pattern

## Pattern
Converting information from one form to another — reshaping data while preserving its essential meaning.

## Structure
```
Given: Information in one form that needs to be in a different form
Apply: Define a transformation that converts the shape without losing essential content
Yield: The same underlying information in a new, more useful representation
```

## When to Use
- When information is in the wrong format for the next step of reasoning
- When raw observations need to be structured for analysis
- When multiple transformations need to chain together (ETL-style)
- When the same data needs different representations for different audiences

## How It Works
1. Identify the current form and the target form
2. Define the transformation: what stays, what changes shape, what gets discarded
3. Apply the transformation, preserving essential meaning
4. Verify the output: does it faithfully represent the input in the new form?
5. Chain transformations for multi-step reshaping

## Example
You conducted 20 customer interviews and now need to present findings to different audiences.

1. **Raw form:** 20 interview transcripts, each 45 minutes long
2. **Transform to themes:** Extract and group by recurring themes — "pricing concerns," "onboarding confusion," "feature requests"
3. **Transform to executive summary:** Condense themes into 3 bullet points with severity ratings
4. **Transform to action items:** Convert severity ratings into prioritized tasks with owners
5. **Transform to roadmap:** Map action items to quarterly milestones

Each transformation changes the form while preserving the essential customer voice. The roadmap is traceable back to actual quotes.

## Failure Modes
- Lossy transformation: discarding essential information during the conversion
- Meaning drift: the output subtly misrepresents the input after multiple transformation stages
- Over-transformation: reshaping data so many times it becomes disconnected from its source
- Wrong target form: transforming into a shape that doesn't serve the actual downstream need

## Composes With
- **Pipe** — Chain transformations in sequence: transform A | transform B | transform C
- **Map** — Apply a transformation to every element in a collection
- **Result** — Transformations can fail; wrap outcomes in Result
- **Validator** — Validate between transformation stages to catch corruption
- **Batch** — Transform items in batches for efficiency

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`transformer_*`) about a model; implementations are tested against them.
- **Steps chain.** Adding a step at the end never changes what the earlier steps did.
- **Two changes in a row are one change; two selections in a row are one selection.**
- **Looking is not touching.** Take the look away and the outcome is the same.
- **Changing and selecting never adds anything.** What comes out is no more than what went in.
- **Doing it in portions gives the same as doing it all at once**, when each item is handled on its own.

## Antidote
Not every problem needs transformation. Sometimes the raw form is the most useful form, and reshaping it introduces distortion. Before transforming, ask: "Does the downstream consumer actually need a different form, or am I transforming out of habit?" Direct engagement with raw information is sometimes better than a polished derivative.
