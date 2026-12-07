# 071 · agent

Level 5 (Organisms) · family: Programs · introduced 2026-03-03

## What it is

An autonomous AI agent. Receives instructions, plans, executes tools, and delivers results. The most complex organism — and the one that builds all the others in the dark factory.

## Interface

```
agent(config) → Agent

Config:
  name: string
  tools: ToolConfig[]              (available capabilities)
  planner: PlannerConfig           (how to decompose tasks)
  memory: MemoryConfig             (context persistence)
  safety: SafetyConfig             (guardrails and limits)

agent.run(task)          → Promise<Result<output, Error>>
agent.status()           → AgentStatus
agent.stop()             → void
agent.memory()           → MemorySnapshot
agent.on(event, fn)      → unsubscribe

Events: 'plan', 'tool:call', 'tool:result', 'think', 'complete', 'error', 'cost'
```

## Built from

Imports, in the TypeScript code: [cache](055-cache.md) (level 3), [middleware](056-middleware.md) (level 3), [state-machine](061-state-machine.md) (level 3), [store](062-store.md) (level 3), [event-bus](068-event-bus.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4).

## Used by

[council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6).

A change here reaches 5 bricks in all. Beyond the ones above, through them: [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

8 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `agent_denied_never_runs`: A tool that is not allowed never runs: every call in a run is of an allowed tool.
- `agent_within_budget`: The budget holds before every call: a run never spends more than the cost limit and never makes more calls than the step limit.
- `agent_spent_is_the_calls`: What is spent is what the calls cost: every try costs, the failed ones too.
- `agent_tries_bounded`: A step is tried at most `tries` times.
- `agent_denied_ends_the_run`: A refused tool ends the run before anything of it, or after it, runs.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-5/agent` |
| Python | `implementations/python/level-5/agent` |
| Go | `implementations/go/level-5/agent` |
| Rust | `implementations/rust/level-5/src/agent.rs` |
| lunna | `implementations/lunna/level-5/agent.lunna` |
| Reasoning pattern | `implementations/reasoning/level-5/agent` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/agent_diff.py`, 800 cases.

## Faults found

13 rows in `BUGS.md`: 5 failed the spec as it stood, 7 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 308 to 315, 417, 420, 434, 465, 531.

## Spec

`specs/level-5/agent/SPEC.md`, `specs/level-5/agent/SCENARIOS.md`
