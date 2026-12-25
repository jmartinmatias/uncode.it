/**
 * agent --- Level 5 Organism
 *
 * Autonomous agent: receives task, plans (decomposes into steps),
 * executes tools, manages memory/context, delivers results.
 * The organism that runs the factory.
 *
 * Composes from:
 *   - Level-4 task-engine          (plan execution as dependency graphs)
 *   - Level-4 event-bus            (tool calls and observation routing)
 *   - Level-4 data-pipeline        (input processing and context management)
 *   - Level-4 notification-system  (result delivery)
 *   - Level-3 state-machine        (agent lifecycle)
 *   - Level-3 store                (memory and context)
 *   - Level-3 cache                (result and tool output caching)
 *   - Level-3 middleware            (safety checks, logging, cost tracking)
 */

import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'
import { notificationSystem, type NotificationSystem } from '../../level-4/notification-system/notification-system'
import { stateMachine, type Machine } from '../../level-3/state-machine/state-machine'
import { store, type Store } from '../../level-3/store/store'
import { createCache, type Cache } from '../../level-3/cache/cache'
import { middleware as createMiddleware, type Middleware, type MiddlewareFn } from '../../level-3/middleware/middleware'

// ---- Types ----

export interface ToolConfig {
  name: string
  description: string
  execute: (input: Record<string, unknown>) => unknown | Promise<unknown>
  /** Optional cost per call */
  cost?: number
}

export interface PlannerConfig {
  /** Maximum steps to generate. Default 20. */
  maxSteps?: number
  /** Custom planner function: given a task, produce steps. */
  plan?: (task: string, tools: ToolConfig[], memory: MemorySnapshot) => PlanStep[]
}

export interface PlanStep {
  name: string
  tool: string
  input: Record<string, unknown>
  dependsOn?: string[]
}

export interface MemoryConfig {
  /** Maximum memory entries. Default 1000. */
  maxEntries?: number
  /** TTL for memory entries in ms. Default none. */
  ttlMs?: number
}

export interface SafetyConfig {
  /** Maximum total cost. Default Infinity. */
  maxCost?: number
  /** Maximum total steps. Default 100. */
  maxSteps?: number
  /** Maximum execution time in ms. Default 60000. */
  maxTimeMs?: number
  /** Tool allowlist. If set, only these tools can be called. */
  allowedTools?: string[]
  /** Tool denylist (added 29 Nov 2026). These tools are never called. */
  deniedTools?: string[]
  /** Tries after the first failed call of a tool (added 29 Nov 2026). Default 0, as in Python and
   * Go (6 Dec 2026: it was 1 here, 3 in Python and 0 in Go, and every try is billed, so one
   * failing tool was called, and paid for, 2, 4 or 1 times). */
  maxRetries?: number
}

/** A call the guardrails refused before it ran (added 29 Nov 2026). */
export class SafetyError extends Error {
  constructor(readonly reason: 'denied' | 'cost' | 'steps', readonly tool: string, message: string) {
    super(message)
  }
}

export interface AgentConfig {
  name: string
  tools: ToolConfig[]
  planner?: PlannerConfig
  memory?: MemoryConfig
  safety?: SafetyConfig
  notifications?: {
    /** run answers when the result has been told, or after the last try: with the default of 3 retries a
     *  channel that is down holds the answer back for 7 seconds. */
    channels: Record<string, { maxRetries?: number; retryDelayMs?: number; send: (to: string, subject: string, body: string) => Promise<{ status: 'sent' | 'failed' }> }>
    templates?: Record<string, { subject: string; body: string }>
  }
}

export type AgentState = 'idle' | 'planning' | 'executing' | 'reporting' | 'error' | 'stopped'

export interface MemoryEntry {
  key: string
  value: unknown
  timestamp: number
  type: 'fact' | 'observation' | 'result' | 'error'
}

export interface MemorySnapshot {
  entries: MemoryEntry[]
  size: number
}

export interface AgentStatus {
  name: string
  state: AgentState
  currentTask?: string
  stepsCompleted: number
  totalCost: number
  uptime: number
}

export interface AgentEventMap {
  plan: { task: string; steps: PlanStep[] }
  'tool:call': { tool: string; input: Record<string, unknown> }
  'tool:result': { tool: string; result: unknown; durationMs: number; cost: number }
  think: { thought: string }
  complete: { task: string; result: unknown }
  error: { task: string; error: string }
  cost: { total: number; step: number }
}

type AgentEventName = keyof AgentEventMap
type Unsubscribe = () => void

export interface Agent {
  run(task: string): Promise<{ ok: boolean; result?: unknown; error?: string; safety?: { reason: 'denied' | 'cost' | 'steps'; tool: string } }>
  status(): AgentStatus
  stop(): void
  memory(): MemorySnapshot
  on<E extends AgentEventName>(event: E, fn: (data: AgentEventMap[E]) => void): Unsubscribe
}

// ---- Default planner ----

function defaultPlanner(task: string, tools: ToolConfig[], _memory: MemorySnapshot): PlanStep[] {
  // Simple sequential planner: create one step per available tool relevant to the task
  // In a real agent, this would use an LLM. Here we create a single-step plan
  // using the first tool, or decompose based on keywords.
  const steps: PlanStep[] = []

  if (tools.length === 0) {
    return [{ name: 'noop', tool: '__noop__', input: { task } }]
  }

  // Simple heuristic: if task mentions a tool name, use that tool
  for (const tool of tools) {
    if (task.toLowerCase().includes(tool.name.toLowerCase())) {
      steps.push({
        name: `${tool.name}_step`,
        tool: tool.name,
        input: { task },
        dependsOn: steps.length > 0 ? [steps[steps.length - 1].name] : undefined,
      })
    }
  }

  // If no specific tool matched, use the first tool
  if (steps.length === 0) {
    steps.push({
      name: 'step_1',
      tool: tools[0].name,
      input: { task },
    })
  }

  return steps
}

const AGENT_STATES: ReadonlySet<string> = new Set<AgentState>(['idle', 'planning', 'executing', 'reporting', 'error', 'stopped'])

function isAgentState(s: string): s is AgentState {
  return AGENT_STATES.has(s)
}

// ---- Factory ----

// Stable cache key: sorts object keys to produce consistent output regardless of insertion order
function stableCacheKey(toolName: string, input: Record<string, unknown>): string {
  const sortedKeys = Object.keys(input).sort()
  const parts = sortedKeys.map(k => `${k}:${typeof input[k] === 'object' ? JSON.stringify(input[k], Object.keys(input[k] as object).sort()) : String(input[k])}`)
  return `${toolName}|${parts.join('|')}`
}

/** Create an autonomous agent with planning, tool execution, memory, and safety guardrails. */
export function agent(config: AgentConfig): Agent {
  const {
    name,
    tools,
    planner: plannerConfig,
    memory: memoryConfig,
    safety: safetyConfig,
  } = config

  const maxCost = safetyConfig?.maxCost ?? Infinity
  const maxSteps = safetyConfig?.maxSteps ?? 100
  const maxTimeMs = safetyConfig?.maxTimeMs ?? 60000
  const allowedTools = safetyConfig?.allowedTools
  const deniedTools = safetyConfig?.deniedTools ?? []
  const maxRetries = safetyConfig?.maxRetries ?? 0
  const maxMemory = memoryConfig?.maxEntries ?? 1000
  const memoryTtl = memoryConfig?.ttlMs

  // L3: State machine for agent lifecycle
  const lifecycle = stateMachine({
    initial: 'idle',
    states: {
      idle: { on: { PLAN: 'planning', STOP: 'stopped' } },
      planning: { on: { EXECUTE: 'executing', ERROR: 'error', STOP: 'stopped' } },
      executing: { on: { REPORT: 'reporting', ERROR: 'error', REPLAN: 'planning', STOP: 'stopped' } },
      reporting: { on: { DONE: 'idle', ERROR: 'error' } },
      error: { on: { RESET: 'idle', STOP: 'stopped' } },
      stopped: {},
    },
  })

  // L3: Store for memory/context
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const memoryStore = store<{ entries: MemoryEntry[] }>({ entries: [] }, { maxHistory: 1 })

  // L3: Cache for tool outputs
  const toolCache = createCache<string, unknown>({
    maxSize: 500,
    ttlMs: memoryTtl,
  })

  // L4: Event bus for internal communication
  const bus = eventBus({ persistent: true })

  // L4: Task engine for step execution
  const engine = taskEngine({ retries: 0 }) // the agent's own tries are the only ones

  // L4: Notification system for result delivery
  const notifications = config.notifications
    ? notificationSystem({
        channels: config.notifications.channels,
        templates: config.notifications.templates ?? {},
        defaults: { channel: Object.keys(config.notifications.channels)[0], priority: 'normal' },
      })
    : null

  // L3: Safety middleware chain (built once, reused for every tool call)
  const safetyPipeline = createMiddleware<{ tool: string; input: Record<string, unknown>; execute: (input: Record<string, unknown>) => unknown | Promise<unknown> }, unknown>(
    async (req, next) => {
      // Check tool allowlist
      if (allowedTools && !allowedTools.includes(req.tool)) {
        throw new Error(`Tool '${req.tool}' is not in the allowed tools list`)
      }
      return next(req)
    },
  ).use(async (req, _next) => {
    // Terminal handler: execute the tool
    return req.execute(req.input)
  })

  // Tool registry
  const toolMap = new Map<string, ToolConfig>()
  for (const tool of tools) {
    toolMap.set(tool.name, tool)
  }

  // Concurrency guard: prevent concurrent run() calls sharing mutable state
  let running = false

  // Metrics
  let totalCost = 0
  let stepsCompleted = 0
  let startTime = 0
  let currentTask: string | undefined

  // Event emitter (using bus for events)
  const eventHandlers: Map<string, Array<(data: unknown) => void>> = new Map()

  function emit<E extends AgentEventName>(event: E, data: AgentEventMap[E]): void {
    bus.publish(`agent:${event}`, data)
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call that emitted.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  // Memory management
  function addMemory(entry: Omit<MemoryEntry, 'timestamp'>): void {
    const fullEntry: MemoryEntry = { ...entry, timestamp: Date.now() }
    memoryStore.update(s => {
      const entries = [...s.entries, fullEntry]
      // Trim to max
      if (entries.length > maxMemory) {
        entries.splice(0, entries.length - maxMemory)
      }
      return { entries }
    })
  }

  function getMemorySnapshot(): MemorySnapshot {
    const state = memoryStore.get()
    let entries = state.entries
    // Filter expired entries if TTL is set
    if (memoryTtl) {
      const cutoff = Date.now() - memoryTtl
      entries = entries.filter(e => e.timestamp > cutoff)
    }
    return { entries, size: entries.length }
  }

  // The step's own error: the task engine reports only that a step failed.
  let stepError: unknown = undefined

  /**
   * Refuse a call before it runs: a tool that is not allowed, one step past the step limit, or a
   * cost past the cost limit, for this run (rules proved in Lean, Level5.lean, `agent_*`).
   */
  function guard(toolName: string, tool: ToolConfig): void {
    if (allowedTools && !allowedTools.includes(toolName)) {
      throw new SafetyError('denied', toolName, `Tool '${toolName}' is not in the allowed tools list`)
    }
    if (deniedTools.includes(toolName)) {
      throw new SafetyError('denied', toolName, `Tool '${toolName}' is denied`)
    }
    if (stepsCompleted + 1 > maxSteps) {
      throw new SafetyError('steps', toolName, `Step limit reached: ${maxSteps}`)
    }
    if (totalCost + (tool.cost ?? 0) > maxCost) {
      throw new SafetyError('cost', toolName, `Cost limit reached: ${totalCost} + ${tool.cost ?? 0} > ${maxCost}`)
    }
  }

  /**
   * Call a tool, trying again after a failure. Every try is checked by the guardrails before it
   * runs, counts as a step and costs the tool's cost. Until 29 Nov 2026 the cost and the step
   * limits were checked after the call, so the call that passed them had already run; a failed
   * try cost nothing; and the tries were the task engine's, one more whatever the safety said.
   */
  async function executeTool(toolName: string, input: Record<string, unknown>): Promise<unknown> {
    const tool = toolMap.get(toolName)
    if (!tool) {
      throw new Error(`Unknown tool: ${toolName}`)
    }

    emit('tool:call', { tool: toolName, input })

    // Check cache (stable key: sorted object keys to avoid ordering differences)
    const cacheKey = stableCacheKey(toolName, input)
    const cached = toolCache.get(cacheKey)
    if (cached.kind === 'some') {
      emit('tool:result', { tool: toolName, result: cached.value, durationMs: 0, cost: 0 })
      return cached.value
    }

    let lastError: unknown = undefined
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      guard(toolName, tool)
      const cost = tool.cost ?? 0
      totalCost += cost
      stepsCompleted++
      emit('cost', { total: totalCost, step: cost })

      const start = Date.now()
      const safetyResult = await safetyPipeline.run({ tool: toolName, input, execute: tool.execute })
      if (safetyResult.kind === 'ok') {
        const result = safetyResult.value
        emit('tool:result', { tool: toolName, result, durationMs: Date.now() - start, cost })
        toolCache.set(cacheKey, result)
        addMemory({ key: `tool:${toolName}`, value: result, type: 'observation' })
        return result
      }
      lastError = safetyResult.error
      addMemory({ key: `error:${toolName}`, value: safetyResult.error.message, type: 'error' })
    }
    throw lastError
  }

  const agentInstance: Agent = {
    async run(task: string): Promise<{ ok: boolean; result?: unknown; error?: string; safety?: { reason: 'denied' | 'cost' | 'steps'; tool: string } }> {
      if (lifecycle.state() === 'stopped') {
        return { ok: false, error: 'Agent is stopped' }
      }

      if (running) {
        return { ok: false, error: 'Agent is already executing a task. Concurrent run() calls are not supported.' }
      }
      running = true

      currentTask = task
      startTime = Date.now()
      totalCost = 0
      stepsCompleted = 0
      stepError = undefined

      // Store task in memory
      addMemory({ key: 'task', value: task, type: 'fact' })

      try {
        // Phase 1: Planning
        lifecycle.send('PLAN')
        emit('think', { thought: `Planning task: ${task}` })

        const planFn = plannerConfig?.plan ?? defaultPlanner
        const maxPlanSteps = plannerConfig?.maxSteps ?? 20
        let steps = planFn(task, tools, getMemorySnapshot())

        // Trim steps to max
        if (steps.length > maxPlanSteps) {
          steps = steps.slice(0, maxPlanSteps)
        }

        emit('plan', { task, steps })

        // Phase 2: Execution via task engine
        lifecycle.send('EXECUTE')

        // Define workflow from plan steps
        const workflowName = `agent_task_${Date.now()}`
        const stepDefs: StepDefinition[] = steps.map(step => ({
          name: step.name,
          dependsOn: step.dependsOn,
          fn: async (input: Record<string, unknown>) => {
            // Check time limit
            if (Date.now() - startTime > maxTimeMs) {
              throw new Error(`Time limit exceeded: ${maxTimeMs}ms`)
            }

            if (step.tool === '__noop__') {
              return step.input
            }

            try {
              return await executeTool(step.tool, { ...step.input, ...input })
            } catch (e) {
              stepError = e
              throw e
            }
          },
        }))

        engine.define(workflowName, stepDefs)
        const result = await engine.run(workflowName, { task })

        // Phase 3: Reporting
        lifecycle.send('REPORT')

        if (result.kind === 'ok') {
          addMemory({ key: 'result', value: result.value, type: 'result' })
          emit('complete', { task, result: result.value })

          // Deliver result via notification system if configured
          if (notifications) {
            await notifications.send({
              to: 'system',
              template: 'agent-result',
              data: { task, result: JSON.stringify(result.value) },
            }).catch((e) => {
              bus.publish('notification:error', { error: e instanceof Error ? e.message : String(e) })
            })
          }

          lifecycle.send('DONE')
          currentTask = undefined
          return { ok: true, result: result.value }
        } else {
          // Attempt self-correction: re-plan with failure context
          addMemory({ key: 'failure', value: result.error.message, type: 'error' })
          const own = stepError instanceof Error ? stepError : result.error
          emit('error', { task, error: own.message })
          lifecycle.send('DONE')
          currentTask = undefined
          return stepError instanceof SafetyError
            ? { ok: false, error: own.message, safety: { reason: stepError.reason, tool: stepError.tool } }
            : { ok: false, error: own.message }
        }
      } catch (e) {
        const errorMsg = e instanceof Error ? e.message : String(e)
        addMemory({ key: 'error', value: errorMsg, type: 'error' })
        emit('error', { task, error: errorMsg })

        // Try to transition to error state
        try { lifecycle.send('ERROR') } catch { /* already in error or stopped */ }
        try { lifecycle.send('RESET') } catch { /* may already be in idle */ }

        currentTask = undefined
        return { ok: false, error: errorMsg }
      } finally {
        running = false
      }
    },

    status(): AgentStatus {
      return {
        name,
        state: isAgentState(lifecycle.state()) ? lifecycle.state() as AgentState : 'error',
        currentTask,
        stepsCompleted,
        totalCost,
        uptime: startTime > 0 ? Date.now() - startTime : 0,
      }
    },

    stop(): void {
      try { lifecycle.send('STOP') } catch { /* may be in a state that can't stop */ }
      currentTask = undefined
    },

    memory(): MemorySnapshot {
      return getMemorySnapshot()
    },

    on<E extends AgentEventName>(event: E, fn: (data: AgentEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },
  }

  return agentInstance
}

export default { agent }
