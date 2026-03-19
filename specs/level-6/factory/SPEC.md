# SPEC: factory

## Purpose
The dark factory runtime. The autonomous build system that reads specs, invokes builders (L5 agents), runs council evaluation, retries on failure, locks on success, and progresses through levels. The ouroboros -- it composes ALL lower levels to produce ALL lower levels.

## Composed From (Level 5)
- `agent` — autonomous task execution (builder agents + evaluator agents)
- `cli-tool` — command-line interface for factory control
- `web-service` — HTTP dashboard for monitoring

## Composed From (Level 4)
- `task-engine` — DAG-based level progression
- `event-bus` — build events, notifications
- `data-pipeline` — spec ingestion, code generation
- `bug-detector` — quality regression detection
- `notification-system` — build results delivery

## Interface (pseudocode)
```
factory(config) -> Factory

Config:
  languages: string[]                   (target languages)
  levels: number[]                      (levels to build, e.g. [0,1,2,3,4,5])
  primitives: Record<number, string[]>  (primitives per level)
  maxRetries: number                    (retry limit per build, default 3)
  builderAgent: (lang, level, prim) -> Agent
  evaluatorAgent: (lang, level, prim) -> Agent
  readSpec: (level, primitive) -> string
  lockThreshold: number                 (score threshold 0-1, default 0.8)

factory.build(lang, level, primitive)   -> Promise<BuildResult>
factory.buildLevel(lang, level)         -> Promise<BuildResult[]>
factory.buildAll()                      -> Promise<BuildResult[]>
factory.status()                        -> Record<string, PrimitiveState>
factory.on(event, fn)                   -> unsubscribe

BuildResult:
  ok: boolean
  lang: string
  level: number
  primitive: string
  code?: string
  score?: number
  error?: string
  attempts: number

PrimitiveState:
  lang: string
  level: number
  primitive: string
  state: 'pending' | 'building' | 'evaluating' | 'locked' | 'failed' | 'retrying'
  attempts: number
  lastError?: string
  code?: string
  score?: number

Events:
  'build:start', 'build:success', 'build:fail', 'build:retry', 'build:lock'
  'level:complete', 'factory:complete'
```

## Behavior
- Initializes state for all language/level/primitive combinations as 'pending'
- Build flow: read spec -> invoke builder agent -> receive code -> invoke evaluator agent -> receive score
- If score >= lockThreshold: state transitions to 'locked', emits build:success + build:lock
- If score < lockThreshold and retries remain: state transitions to 'retrying', re-runs build flow
- If score < lockThreshold and retries exhausted: state transitions to 'failed', emits build:fail
- Already-locked primitives are skipped on subsequent build() calls
- buildLevel() builds all primitives within a level using task-engine DAG (parallel where possible)
- buildAll() processes levels in ascending order (each level depends on the previous)
- Emits level:complete when all primitives in a level are locked
- Emits factory:complete after buildAll() finishes all levels
- Spec-to-code pipeline: data-pipeline ingests specs, parses them, and queues builds
- Error in builder agent: caught, retried, eventually fails if maxRetries exhausted
- State is queryable at any time via status() which returns a snapshot of all primitive states
