---
reviewed: 2026-11-23
---

# Split — Reasoning Pattern

## Pattern
Send the same input to multiple independent analyses simultaneously, collecting diverse perspectives on a single question.

## Structure
```
Given: [one input + multiple analysis functions]
Apply: [feed the same input to every function independently]
Yield: [a collection of results — one per analysis, preserving order]
```

## When to Use
- When a single perspective is insufficient and you need multiple lenses on the same problem
- When you want parallel, independent evaluations to prevent groupthink
- When doing a SWOT analysis, multi-stakeholder review, or any fan-out reasoning
- When you want to see how different frameworks interpret the same data

## How It Works
1. Define the input that needs multi-perspective analysis
2. Define the independent analysis functions (different frameworks, roles, criteria)
3. Feed the same unmodified input to each function
4. Collect all results — do not let any analysis influence the others
5. The results are ordered by function, not by "which finished first" or "which is most convincing"

## Example
Evaluating a business opportunity. Split into three analyses: (1) Financial analyst: "What's the ROI?" (2) Customer researcher: "Is there genuine demand?" (3) Engineer: "Can we build it?" Each gets the same opportunity brief. Each works independently. The results — (positive ROI, weak demand signal, feasible but complex) — reveal that the financial model is optimistic but the demand doesn't support it. No single analysis would have caught this tension.

## Failure Modes
- Letting one analysis contaminate another (anchoring on the first result)
- Splitting into so many perspectives that synthesis becomes impossible
- Not following up with join — split without synthesis is just scattering
- Analyses that are not truly independent (using the same assumptions under different names)

## Composes With
- **join**: After split produces multiple perspectives, join synthesizes them into one conclusion
- **map**: Apply the same analysis to each result for further processing
- **reduce**: Another way to synthesize split results — accumulate perspectives into consensus
- **pipe**: Split is a fan-out stage in a pipeline; join is the fan-in that follows

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`split_*`) on a model; implementations are tested against them.
- **One answer per line of work, in the order the lines were listed**, not the order they finished in.
- **Every line starts from the same input.** One line must not change what the others are looking at.
- **The whole succeeds only when every line does.** If one fails, that failure is the outcome and there are no partial answers.
- **Lines run one after the other stop at the first failure; lines run at once all start**, and the failure reported is that of the first by position.
- **Two sets of lines, one after the other, give the two sets of answers, one after the other.**

## Antidote
**pipe** — When split creates too many parallel threads to manage, pipe forces sequential focus: deal with one thing at a time.
