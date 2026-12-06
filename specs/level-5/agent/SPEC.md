# SPEC: agent

## Purpose
An autonomous AI agent. Receives instructions, plans, executes tools, and delivers results. The most complex organism — and the one that builds all the others in the dark factory.

## Composed From (Level 4)
- `task-engine` — plan execution as dependency graphs
- `event-bus` — tool calls and observation routing
- `data-pipeline` — input processing and context management
- `api-gateway` — external API for receiving instructions
- `notification-system` — result delivery

## Composed From (Level 3)
- `state-machine` — agent lifecycle (idle → planning → executing → reporting)
- `store` — memory and context
- `cache` — result and tool output caching
- `middleware` — safety checks, logging, cost tracking

## Interface (pseudocode)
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

## Behavior
- Receives task → planner decomposes into steps with tool calls
- Steps execute via task engine (supports dependencies, parallel, retry)
- Tools are wrappers around Level 3-4 capabilities (api-client, cache, etc.)
- Memory persists across runs (conversation context, learned facts)
- Safety: cost limits, tool allowlists, output validation
- Self-correction: if a step fails, agent re-plans with failure context
- Observation loop: tool result → think → next action (ReAct pattern)
- Cost tracking: every LLM call and tool call has measured cost
- Composable: agents can call other agents as tools (multi-agent)
- This is the organism that, given specs, builds all other organisms.

## The Meta-Layer
This spec describes the thing that reads specs and builds implementations. The dark factory's soul. When this agent works, uncode.it works. Level 5 building Level 0-4.

## Rules proved (29 Nov 2026)
Proved in Lean (`agent_*` in `proofs/lean/Uncode/Level5.lean`) on a model of the guardrails: a
plan is a list of tools, one per step, run in order. Before every call the agent asks: is the tool
allowed (the allowlist and the denylist together), would one more call pass the step limit, would
the tool's cost pass the cost limit. A refusal ends the run there, before the call. A step is tried
up to `maxRetries + 1` times, and every try is a call: it counts as a step and costs the tool's
cost. The limits hold per run. Planning, memory, events and time are outside the model. The code is
tested against these rules.
- **A tool that is not allowed never runs,** whoever made the plan, and asking for one ends the run.
- **The budget holds before every call:** a run never spends more than the cost limit, nor makes more calls than the step limit.
- **What is spent is what the calls cost,** the failed tries included.
- **A step is tried at most `maxRetries + 1` times.** `maxRetries` is 0 unless set, in all three
  languages (6 Dec 2026: the default was 3 in Python, 1 in TypeScript and 0 in Go; with every try
  billed, one failing tool was called, and paid for, 4, 2 or 1 times by default).
- **How a refusal comes back.** Python: `run` returns `Err(error)` whose `error` is a `SafetyError`
  (`reason` 'denied', 'cost' or 'steps', and `tool`); it does not raise it, and the only thing `run`
  raises is `RuntimeError` for a stopped agent. TypeScript: the result is not ok and its error is a
  `SafetyError`. Go: `Run` returns a `*SafetyError` as its error. (6 Dec 2026: the notes of 29 Nov
  said Python's `run` raises `SafetyError`. The code never did; the words are corrected, not the code.)

### The code against the definition itself (29 Nov 2026)
`scripts/agent_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/AgentDiff.lean`), beside the agent in Python, TypeScript and Go, with a plan given
by the test: one to four tools with random costs, some not allowed, each failing on chosen calls,
plans of up to seven steps, random limits and tries. Every call made, in order, what was spent, and
how the run ended (done, refused tool, cost, steps, failed tool) must agree. In the Go check the
planner answers a refusal with a plan around it, which must not run. In the test suite: 800 cases
(231 done, 177 refused, 185 on the cost limit, 112 on the step limit, 95 on a failed tool), all three
agree, and on two more seeds. The old code could not run these plans within the rules; its faults
were shown by tests that fail on it. Nine planted faults were caught on 300 cases: in Python the
allowlist off (70 disagreed), the cost checked after the call (69), one step over (39), a failed try
free (44), one try too many (31); in TypeScript the cost checked after (69) and one try too many
(31); in Go one step over (39) and re-planning around a refusal (25, once the check's planner did
re-plan).

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python: a plan from `planner_fn` ran tools off the allowlist.**
- **All three: the cost limit did not stop the call that would pass it;** Go charged 0.01 a call whatever the tool.
- **All three: the step limit was not a limit on this run's calls.**
- **Python and TypeScript: a failed try was free; Go did not try again, TypeScript's tries were the engine's.**
- **Go: a refusal was re-planned around; TypeScript: no denylist; Python and TypeScript: the error did not say why a run ended.**
