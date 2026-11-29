---
reviewed: 2026-03-27
---

# Task Engine — Reasoning Pattern

## Pattern
Orchestrate a multi-step reasoning workflow where steps have dependencies, can run in parallel, and can pause for external input before continuing.

## Structure
```
Given: [a complex goal that requires multiple dependent reasoning steps]
Apply: [decompose into tasks, resolve dependencies, execute in order, pause when human input is needed]
Yield: [the final result, assembled from the outputs of all completed steps]
```

## When to Use
- When a problem requires several distinct phases that depend on each other's outputs
- When some reasoning steps can proceed in parallel while others must wait
- When a decision process requires human judgment at specific checkpoints
- When you need to track progress and handle failures gracefully across a long reasoning chain

## How It Works
1. Define the workflow — name each step, specify what it does and what it depends on
2. Resolve the dependency graph — determine which steps can run in parallel and which must wait
3. Execute ready steps, feeding each step the outputs of its dependencies
4. When a step is marked as requiring human input, pause the workflow and wait
5. On failure, retry according to policy — then either recover or report the failure with full context

## Example
Writing a research paper is a task engine. Step 1 (literature review) and Step 2 (data collection) run in parallel — neither depends on the other. Step 3 (analysis) depends on both. Step 4 (draft) depends on analysis. Step 5 (peer review) is a human-in-the-loop step — the workflow pauses until a reviewer provides feedback. Step 6 (revision) depends on the review. If data collection fails, it retries with a different source. The engine tracks which steps are complete, which are blocked, and what the overall status is.

## Failure Modes
- Over-decomposition — breaking reasoning into so many micro-steps that the overhead exceeds the benefit
- Phantom dependencies — marking steps as dependent when they could actually run in parallel
- Stalled workflows — human-in-the-loop steps that never receive input, blocking everything downstream
- Retry loops — retrying a fundamentally broken step instead of recognizing it needs redesign

## Composes With
- **data-pipeline**: Each pipeline stage can be a task in the workflow
- **auth-system**: Verify authorization before executing sensitive steps
- **bug-detector**: Monitor each task's output for signs of reasoning errors

## Antidote
**reduce** — When the task engine's complexity obscures the reasoning, collapse everything into a single accumulative pass that processes inputs one at a time.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`task_*`) on a model; implementations are tested against them.
- **Nothing starts before what it needs is finished.**
- **A plan that cannot finish (it waits for something that is not in it, or two parts wait for each other) is refused before it starts.**
- **When one part has failed, start nothing new;** let what is running finish, then report the failure.
- **"Done" means every part was done.**

