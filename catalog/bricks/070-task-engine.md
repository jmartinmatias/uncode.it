# 070 · task-engine

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

Orchestrate complex multi-step workflows with dependencies, retries, and human-in-the-loop. The "brain" organ: manages task graphs where steps depend on each other's outputs.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2), [state-machine](061-state-machine.md) (level 3), [store](062-store.md) (level 3).

## Used by

[agent](071-agent.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6).

A change here reaches 7 bricks in all. Beyond the ones above, through them: [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

14 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `task_ready_has_its_dependencies`: A step that starts has not run before, and every dependency has completed.
- `task_retries`: A step is tried until it succeeds, at most `retries + 1` times: it completes when it fails no more than `retries` times, and fails otherwise.
- `tWaveGo_other`: A wave only changes the steps it runs.
- `task_nothing_starts_after_a_failure`: Once a step has failed, the steps after it in its wave do not start: no mark is added.
- `task_failure_stops`: When the waves fail, nothing more starts: the run ends with that wave.
- `tRun_inv`: What every wave keeps true stays true through a whole run.
- `task_ok_means_every_step_done`: A workflow that succeeds ran every one of its steps to completion.
- `tWave_keeps_both`: Two steps that each wait for the other never run: from a state where both are pending, no wave starts either.
- `task_unknown_dependency_refused`: A step that depends on a step that does not exist never runs, so the workflow is refused.
- `task_cycle_refused`: Two steps that depend on each other never run, so the workflow is refused.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/task-engine` |
| Python | `implementations/python/level-4/task-engine` |
| Go | `implementations/go/level-4/task-engine` |
| Rust | `implementations/rust/level-4/src/task_engine.rs` |
| lunna | `implementations/lunna/level-4/task_engine.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/task-engine` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/task_engine_diff.py`, 600 cases.

## Faults found

15 rows in `BUGS.md`: 6 failed the spec as it stood, 7 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 246 to 254, 465, 501 to 502, 527, 823, 841.

## Spec

`specs/level-4/task-engine/SPEC.md`, `specs/level-4/task-engine/SCENARIOS.md`
