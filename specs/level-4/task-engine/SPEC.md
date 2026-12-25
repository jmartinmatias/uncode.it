# SPEC: task-engine

## Purpose
Orchestrate complex multi-step workflows with dependencies, retries, and human-in-the-loop. The "brain" organ: manages task graphs where steps depend on each other's outputs.

## Composed From (Level 3)
- `state-machine`: task lifecycle (pending → running → completed/failed/waiting)
- `pipeline`: sequential step execution
- `queue`: task scheduling
- `worker`: parallel task execution
- `store`: workflow state persistence
(Corrected 30 Nov 2026: `monitor` (progress tracking) was listed here until then, and no language's code used it; the TypeScript and Python code created or loaded it and never called it.)

## Interface (pseudocode)
```
taskEngine(config) → TaskEngine

Config:
  concurrency: number
  retries: number
  persistence: boolean   (TypeScript; Python took it until 25 Dec 2026 and never read it)

engine.define(name, steps)        → void  (register a workflow template)
engine.run(name, input)           → Promise<Result<output, Error>>
engine.runId(id)                  → WorkflowStatus
engine.pause(id)                  → void
engine.resume(id)                 → void
engine.cancel(id)                 → void
engine.inject(id, stepName, data) → void  (provide human input for waiting step)
engine.list(filter?)              → WorkflowStatus[]
engine.on(event, fn)              → unsubscribe

Step types:
  { name, fn }                    : automatic step
  { name, fn, dependsOn: [] }    : step with dependencies
  { name, type: 'human' }        : waits for inject()
  { name, fn, parallel: true }   : runs concurrently with peers

Events: 'step:start', 'step:complete', 'step:error', 'workflow:complete', 'workflow:failed', 'waiting'
```

## Behavior
- Workflows are DAGs of steps (not just linear pipelines). One of no steps succeeds
- Steps with dependsOn only run after all dependencies complete
- Step output is available to dependent steps as input
- Parallel steps without dependencies run concurrently
- Human steps pause the workflow until inject() provides data
- Retry: failed steps retry N times before workflow fails
- Pause/resume: stops execution, preserves state for later continuation. A step that runs goes on; no other starts until the resume (25 Dec 2026: in Python too, where the rest of a wave started all the same). A run whose last step ends while it is paused has ended, as completed or failed
- Cancel: stops execution, marks workflow as cancelled. It stays cancelled, with no `workflow:failed`, and a step that fails is not tried again (25 Dec 2026: Go and Python ended it as failed). A run that has ended stays as it ended
- Persistent mode: workflow state survives process restarts
- Each workflow run gets a unique ID for tracking

## Rules proved (29 Nov 2026)
Proved in Lean (`task_*` in `proofs/lean/Uncode/Level4.lean`) on a model: steps numbered from 0,
each with the steps it depends on and a number of failures before it succeeds. The workflow runs in
waves: every step not yet run whose dependencies have all completed runs, in the order listed.
Human steps, pausing, cancelling and the values passed between steps are outside the model. The code
is tested against these rules.
- **A step starts only when it has not run and every step it depends on has completed.**
- **A step is tried at most `retries + 1` times:** it completes when it fails no more than `retries` times, and fails otherwise.
- **Once a step has failed, no other step starts,** and the workflow fails.
- **A workflow that succeeds ran every one of its steps to completion.**
- **A dependency on a step that does not exist, or two steps that depend on each other, is refused** (`define` raises, throws or returns an error).

### The code against the definition itself (29 Nov 2026)
`scripts/task_engine_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/TaskEngineDiff.lean`), beside the engine in Python, TypeScript and Go, one step
at a time (`concurrency` 1), with up to six steps, some missing or circular dependencies, failures
and retries. Refused or not, the tries in order, how each step ended and the result must agree. In
the test suite: 600 cases (125 refused, 314 with a failure), all three agree. On the code as it was
before this round, Python disagreed in 327 cases, TypeScript in 140 and Go in 178. Five faults
planted in the Python engine were caught: one dependency enough (5 of 600 disagreed), one try too
many (314), the run going on after a failure (it never ends; the check stops it), no check at
`define` (125), the rest of the wave starting after a failure (140).

### Fixed (29 Nov 2026, reproduced before the fix)
- **Python: a step two levels below a failed one ran.**
- **Python: a missing dependency or a cycle was accepted, and the run gave Ok** with those steps never run.
- **TypeScript: `concurrency` was never used.**

### Choices made where this spec was silent (29 Nov 2026)
- **Two steps with one name are refused.**
- **Once a step has failed no other starts; the running ones finish; then the workflow fails** (Python ran on, Go started steps already ready, TypeScript answered before its layer ended).
- **Waves, in all three:** a wave starts when the one before has ended. Go used to start a step as soon as its dependencies were done; a fast branch now waits for the slower steps of its wave, as it already did in Python and TypeScript.
- **A step gets the workflow's input and its own dependencies' outputs** (TypeScript gave it every output so far). Python keeps its own shape: one dependency's output as it is, several as a dict, none: the workflow's input.
- **A step's own `retries`, when given, wins over the engine's,** also when it is 0 (Python).
- **Go: `concurrency` below 1 counts as 1.**
- **In all three, `retries` below zero counts as none and `concurrency` below 1 counts as 1**
  (6 Dec 2026, as BUGS rows 216 and 254 chose for other bricks). Before: Go's `WithRetries(-1)` ran
  no step and `Run` reported no error; Python made no try, for the engine's `retries` and for a
  step's own; TypeScript failed with "Error: undefined"; Python's `concurrency=0` waited for ever.

### The holdout scenarios against the code (29 Nov 2026)
Run against TypeScript: S1, S3, S10 and S11 pass. The others use an API no language has:
- S2, S4, S9: a step is `fn(input, deps)`, the outputs of the steps it depends on in `deps`. Every
  language gives one argument, the workflow's input with each dependency's output added under its
  name ("Step output is available to dependent steps as input"), so `deps.fetch` is `input.fetch`.
- S5 expects a failing step to be tried again with no `retries` set; every language defaults to 0.
- S6-S8 read an id from what `run` returns; `run` gives a promise of the result, and the id is found
  with `list`.
**Decided 30 Nov 2026: the scenarios moved to the API;** S2 and S4 to S9 are rewritten.
