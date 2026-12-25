# 076 · factory

Level 6 (Factory) · family: Self-building · introduced 2026-03-19

## What it is

The dark factory runtime. The autonomous build system that reads specs, invokes builders (L5 agents), runs council evaluation, retries on failure, locks on success, and progresses through levels. The ouroboros -- it composes ALL lower levels to produce ALL lower levels.

## Interface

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

## Built from

Imports, in the TypeScript code: [event-bus](068-event-bus.md) (level 4), [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5).

## Used by

[federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

10 theorems in `proofs/lean/Uncode/Level6.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `factory_locked_is_skipped`: A locked brick is not built again: nothing changes and nothing is called.
- `factory_build_bounded`: A build tries at most `maxRetries + 1` times, leaves the state of every other brick as it was, and ends locked or failed; it fails only when every try was used and none reached the lock threshold.
- `factory_locks_at_first_good`: A build locks at the first try that reaches the lock threshold: if the first try is good, the brick is locked after one call.
- `factory_locked_stays_locked`: A locked brick stays locked, whatever is built after.
- `factory_levels_in_order`: Levels go in order: the bricks of a later level are built only when every brick of the levels before is locked.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-6/factory` |
| Python | `implementations/python/level-6/factory` |
| Go | `implementations/go/level-6/factory` |
| Rust | `implementations/rust/level-6/src/factory.rs` |
| lunna | `implementations/lunna/level-6/factory.lunna` |
| Reasoning pattern | `implementations/reasoning/level-6/factory` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/factory_diff.py`, 800 cases.

## Faults found

14 rows in `BUGS.md`: 7 failed the spec as it stood, 5 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 345 to 353, 415, 421, 435, 502, 841.

## Spec

`specs/level-6/factory/SPEC.md`, `specs/level-6/factory/SCENARIOS.md`
