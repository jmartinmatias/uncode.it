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
- `bug-detector` — quality regression detection
- `notification-system` — build results delivery

(Corrected 30 Nov 2026: `data-pipeline` (spec ingestion, code generation) was listed here until then, and no language's code used it; the TypeScript and Python code created or loaded it and never called it.)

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

## Rules proved (29 Nov 2026)
Proved in Lean (`factory_*` in `proofs/lean/Uncode/Level6.lean`) on a model of the build loop: a
brick's build is a row of tries; a try makes the code and scores it, or fails; a try that scores at
least the lock threshold locks the brick and ends the build; otherwise the next try starts, up to
`maxRetries + 1` tries; then the brick has failed. A locked brick is not built again. Building
everything goes level by level and stops after a level that is not all locked. Agents, specs,
events and parallelism are outside the model. The code is tested against these rules.
- **A locked brick is not built again.**
- **A build tries at most `maxRetries + 1` times, touches no other brick, and ends locked or failed;** it fails only when every try was used and none reached the lock threshold.
- **A build locks at the first good try.**
- **A locked brick stays locked.**
- **Levels go in order:** a level that is not all locked stops the levels above it.

Choices made where the spec was silent or the three languages differed (29 Nov 2026): `maxRetries`
counts the tries after the first (the old count made `maxRetries` 0 mean no try at all); a score
that equals the threshold locks; an evaluation without a score counts as 0. In Python, which
builds targets with dependencies rather than levels, a target is built only when everything below
it is locked.

### The code against the definition itself (29 Nov 2026)
`scripts/factory_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/FactoryDiff.lean`),
beside the factory in Python, TypeScript and Go, with one to three levels of one to three bricks
whose builders fail or score on chosen tries, random retries and thresholds, and builds of one
brick or of everything in any order. Every brick's state, its tries in its last build, and the
builder's calls in all must agree. In the test suite: 800 cases, all three agree, and on two more
seeds. Nine planted faults were caught on 300 cases: in Python a locked brick built again (106
disagreed), the retries counted as tries (285), the threshold strict (43), only the direct
dependencies checked (2), no dependency checked (153); in TypeScript the levels not stopped (153)
and a locked brick built again (106); in Go one try too many (273) and a failed brick skipped
instead of a locked one (198).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python and Go: a locked brick was built again.**
- **Python: what depends on a failed target was built; TypeScript: every level was built whatever happened below.**
- **All three: `maxRetries` counted the tries** (and 0 meant no try). Existing tests changed: one in Python, two in TypeScript, two in Go.
- **Go: the default lock score was 0.7, not 0.8** (one existing test changed); **only levels 0 to 6 were built; results came in the order builds ended.**
- **Python: no scores; TypeScript: a missing score counted as 0.5.**
