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
