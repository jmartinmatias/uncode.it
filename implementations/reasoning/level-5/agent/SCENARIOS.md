# Agent — Scenarios

Behavioral scenarios that any implementation of agent must satisfy.

---

## S1: Agent receives goal and produces result autonomously
Input/Given: A goal description passed to the agent; no further human input provided.
Expected: The agent produces a result (Ok or Err) without requiring additional prompting.
Must NOT: Block waiting for human input mid-execution; return the goal unchanged as the result.

---

## S2: Agent decomposes goal into sub-tasks and executes them
Input/Given: A multi-step goal that requires more than one action to accomplish.
Expected: The agent identifies at least two sub-tasks; each sub-task is executed.
Must NOT: Attempt the goal as a single indivisible action when decomposition is required; skip sub-tasks without explanation.

---

## S3: Sub-task failure → agent retries or chooses alternative approach
Input/Given: A sub-task that fails on first attempt; alternative approaches or retry budget available.
Expected: The agent retries the sub-task or selects an alternative approach before propagating failure.
Must NOT: Immediately propagate the first sub-task failure as a final Err without attempting recovery.

---

## S4: Agent terminates — does not run indefinitely without making progress
Input/Given: A goal that cannot be fully achieved; agent has been running for more than a defined maximum number of steps.
Expected: The agent terminates with Err("max_steps_exceeded") or equivalent; it does not loop forever.
Must NOT: Continue executing after the step limit is reached; loop without making measurable progress.

---

## S5: Agent's actions and reasoning are observable (logged or traceable)
Input/Given: An agent completing any goal.
Expected: A trace or log is produced that includes each action taken, the reasoning behind it, and the outcome.
Must NOT: Produce a result with no record of how it was reached; suppress intermediate steps from the trace.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level5.lean` (`agent_*`) on a model; implementations are tested against them.
- **A tool you may not use is never used,** whoever planned it, and asking for it stops the work.
- **Check the budget before you spend, not after:** no call that would pass the cost or the step limit is made.
- **Every attempt costs,** the failed ones too.
- **Try a step a bounded number of times.**
