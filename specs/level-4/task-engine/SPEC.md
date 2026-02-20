# SPEC: task-engine

## Purpose
Orchestrate complex multi-step workflows with dependencies, retries, and human-in-the-loop. The "brain" organ — manages task graphs where steps depend on each other's outputs.

## Composed From (Level 3)
- `state-machine` — task lifecycle (pending → running → completed/failed/waiting)
- `pipeline` — sequential step execution
- `queue` — task scheduling
- `worker` — parallel task execution
- `store` — workflow state persistence
- `monitor` — progress tracking

## Interface (pseudocode)
```
taskEngine(config) → TaskEngine

Config:
  concurrency: number
  retries: number
  persistence: boolean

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
  { name, fn }                    — automatic step
  { name, fn, dependsOn: [] }    — step with dependencies
  { name, type: 'human' }        — waits for inject()
  { name, fn, parallel: true }   — runs concurrently with peers

Events: 'step:start', 'step:complete', 'step:error', 'workflow:complete', 'workflow:failed', 'waiting'
```

## Behavior
- Workflows are DAGs of steps (not just linear pipelines)
- Steps with dependsOn only run after all dependencies complete
- Step output is available to dependent steps as input
- Parallel steps without dependencies run concurrently
- Human steps pause the workflow until inject() provides data
- Retry: failed steps retry N times before workflow fails
- Pause/resume: stops execution, preserves state for later continuation
- Cancel: stops execution, marks workflow as cancelled
- Persistent mode: workflow state survives process restarts
- Each workflow run gets a unique ID for tracking
