---
reviewed: 2026-11-23
---

# Pipe — Reasoning Pattern

## Pattern
Chain multiple thinking steps in sequence so the output of each becomes the input of the next, forming a complete reasoning pipeline.

## Structure
```
Given: [an initial input + a sequence of reasoning steps]
Apply: [feed the input through each step left-to-right]
Yield: [the final output after all steps have been applied]
```

## When to Use
- When solving a problem requires a clear sequence of transformations (gather, analyze, evaluate, decide)
- When you want to make a reasoning process repeatable and teachable
- When debugging: trace where in the pipeline a conclusion went wrong
- When the problem decomposes naturally into ordered stages

## How It Works
1. Define the initial input (the raw problem, data, or question)
2. List the reasoning steps in order, each taking the previous step's output
3. Execute step 1, pass its result to step 2, pass that result to step 3, and so on
4. The final step's output is your conclusion
5. If any step fails, the pipeline stops — you don't proceed with corrupted intermediate results

## Example
Making a career decision: Start with "I have a job offer." Step 1: Clarify what I value (yields priorities). Step 2: Score the offer against priorities (yields a rating). Step 3: Compare with current situation (yields a delta). Step 4: Factor in risk tolerance (yields a recommendation). Each step transforms the previous output. The pipeline is the decision process.

## Failure Modes
- Skipping steps because the conclusion "feels obvious" from the input
- Letting emotional conclusions leak past intermediate steps instead of flowing through them
- Building pipelines so long that you lose track of what's being transformed
- Not checking intermediate outputs — garbage in, garbage propagated

## Composes With
- **tap**: Insert observation points at any stage of the pipeline
- **guard**: Validate intermediate results before passing them to the next step
- **try-catch**: Wrap individual steps to handle failures without breaking the whole pipeline
- **compose**: Pipe is the N-ary generalization of compose

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` on a model; implementations are tested against them.
- **No steps means no change; one step is that step.**
- **Steps run in the order written, each once**, each taking what the one before produced.
- **Pipelines join end to end**: a long one is the first part followed by the second.
- **When a step fails, that failure is the outcome and nothing after it runs.**

## Antidote
**split** — When a linear pipeline creates tunnel vision, split forces you to consider multiple perspectives at the same stage rather than funneling everything through a single path.
