# Level 6: The Factory

## Purpose

Level 6 is the **self-building factory** — the system that reads specs, generates implementations, evaluates them via council, and locks them. It composes ALL lower levels to produce ALL lower levels. The ouroboros.

## Primitives

### 1. `factory` — The Dark Factory Runtime

The autonomous build system. Reads specs, invokes builders, runs council, retries on failure, locks on success, progresses through levels.

**Composed From:**
- L5: `agent` (autonomous task execution with planning and tools)
- L5: `cli-tool` (command-line interface for factory control)
- L5: `web-service` (HTTP dashboard for monitoring)
- L4: `task-engine` (DAG-based level progression)
- L4: `event-bus` (build events, notifications)
- L4: `data-pipeline` (spec ingestion, code generation)
- L4: `bug-detector` (quality regression detection)
- L4: `notification-system` (build results delivery)

### 2. `council` — The Evaluation Engine

The 5-agent evaluation system as a composable primitive. Reads code + criteria, produces scores, synthesizes feedback.

**Composed From:**
- L5: `agent` (each council member is an agent with a specialized lens)
- L4: `task-engine` (parallel evaluation workflow)
- L4: `event-bus` (score aggregation)
- L3: `pipeline` (evaluate → synthesize → retry flow)

### 3. `evolver` — The Self-Improvement Engine

The system that optimizes the factory itself. Forks workflows, A/B tests build strategies, measures compound effects, selects winners.

**Composed From:**
- L5: `agent` (strategy exploration)
- L4: `task-engine` (experiment orchestration)
- L4: `data-pipeline` (metrics collection and analysis)
- L4: `bug-detector` (regression detection after optimization)
- L3: `store` (experiment state and results)
