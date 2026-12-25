/**
 * task-engine -- Level 4 Organ
 *
 * DAG workflow orchestrator with step dependencies, parallel execution,
 * retries, pause/resume, human-in-the-loop, and persistence.
 *
 * Composes from:
 *   - Level-3 state-machine  (task lifecycle)
 *   - Level-3 pipeline       (sequential step execution)
 *   - Level-3 queue          (task scheduling)
 *   - Level-3 worker         (parallel task execution)
 *   - Level-3 store          (workflow state persistence)
 *   - Level-3 monitor        (progress tracking)
 *   - Level-2 result         (Result type)
 */

import { stateMachine, type Machine, type Context } from '../../level-3/state-machine/state-machine'
import { store, type Store } from '../../level-3/store/store'
import { type Result, ok, err } from '../../level-2/result/index'
import { emitter, type Emitter } from '../../level-2/emitter/index'

// ── Types ────────────────────────────────────────────────────────────────────

export type StepFn = (input: Record<string, unknown>) => unknown | Promise<unknown>

export interface StepDefinition {
  name: string
  fn?: StepFn
  dependsOn?: string[]
  type?: 'auto' | 'human'
  parallel?: boolean
}

export interface WorkflowConfig {
  concurrency?: number
  retries?: number
  persistence?: boolean
}

export type WorkflowState =
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'
  | 'paused'
  | 'cancelled'
  | 'waiting'

export type StepState = 'pending' | 'running' | 'completed' | 'failed' | 'waiting' | 'skipped'

export interface StepStatus {
  name: string
  state: StepState
  result?: unknown
  error?: unknown
  attempts: number
}

export interface WorkflowStatus {
  id: string
  name: string
  state: WorkflowState
  steps: Record<string, StepStatus>
  input: Record<string, unknown>
  output?: unknown
  error?: unknown
  createdAt: number
  updatedAt: number
}

export interface TaskEngineEventMap {
  [key: string]: unknown
  'step:start': { workflowId: string; step: string }
  'step:complete': { workflowId: string; step: string; result: unknown }
  'step:error': { workflowId: string; step: string; error: unknown }
  'workflow:complete': { workflowId: string; output: unknown }
  'workflow:failed': { workflowId: string; error: unknown }
  waiting: { workflowId: string; step: string }
}

type EngineEventName = keyof TaskEngineEventMap
type Unsubscribe = () => void

export interface TaskEngine {
  define(name: string, steps: StepDefinition[]): void
  run(name: string, input: Record<string, unknown>): Promise<Result<unknown, Error>>
  runId(id: string): WorkflowStatus | undefined
  pause(id: string): void
  resume(id: string): void
  cancel(id: string): void
  inject(id: string, stepName: string, data: unknown): void
  list(filter?: Partial<{ name: string; state: WorkflowState }>): WorkflowStatus[]
  on<E extends EngineEventName>(event: E, fn: (data: TaskEngineEventMap[E]) => void): Unsubscribe
}

// ── Helpers ──────────────────────────────────────────────────────────────────

// ID counter moved to instance level (see taskEngine function)

/**
 * Validate that steps form a valid DAG (no cycles, all dependencies exist).
 */
function validateDAG(steps: StepDefinition[]): void {
  const names = new Set(steps.map(s => s.name))
  // Two steps with one name are refused (until 29 Nov 2026 the second hid the first).
  if (names.size !== steps.length) throw new Error('Two steps share a name')

  for (const step of steps) {
    if (step.dependsOn) {
      for (const dep of step.dependsOn) {
        if (!names.has(dep)) {
          throw new Error(`Step '${step.name}' depends on unknown step '${dep}'`)
        }
      }
    }
  }

  // Topological sort to detect cycles
  const visited = new Set<string>()
  const visiting = new Set<string>()
  const stepMap = new Map(steps.map(s => [s.name, s]))

  function visit(name: string): void {
    if (visited.has(name)) return
    if (visiting.has(name)) {
      throw new Error(`Cycle detected in workflow DAG involving step '${name}'`)
    }
    visiting.add(name)
    const step = stepMap.get(name)!
    if (step.dependsOn) {
      for (const dep of step.dependsOn) {
        visit(dep)
      }
    }
    visiting.delete(name)
    visited.add(name)
  }

  for (const step of steps) {
    visit(step.name)
  }
}

/**
 * Compute topological layers: groups of steps that can run in parallel.
 * Returns array of arrays of step names. Each layer's steps have all their
 * dependencies satisfied by previous layers.
 */
function topologicalLayers(steps: StepDefinition[]): string[][] {
  const stepMap = new Map(steps.map(s => [s.name, s]))
  const remaining = new Set(steps.map(s => s.name))
  const completed = new Set<string>()
  const layers: string[][] = []

  while (remaining.size > 0) {
    const layer: string[] = []
    for (const name of remaining) {
      const step = stepMap.get(name)!
      const deps = step.dependsOn ?? []
      if (deps.every(d => completed.has(d))) {
        layer.push(name)
      }
    }
    if (layer.length === 0) {
      throw new Error('Deadlock in DAG: some steps cannot be scheduled')
    }
    for (const name of layer) {
      remaining.delete(name)
      completed.add(name)
    }
    layers.push(layer)
  }

  return layers
}

// ── Workflow state machine config ────────────────────────────────────────────

function createWorkflowMachine(): Machine<Context> {
  return stateMachine({
    initial: 'pending',
    context: {},
    states: {
      pending: {
        on: {
          START: 'running',
          CANCEL: 'cancelled',
        },
      },
      running: {
        on: {
          COMPLETE: 'completed',
          FAIL: 'failed',
          PAUSE: 'paused',
          WAIT: 'waiting',
          CANCEL: 'cancelled',
        },
      },
      waiting: {
        on: {
          RESUME_RUNNING: 'running',
          CANCEL: 'cancelled',
          PAUSE: 'paused',
        },
      },
      paused: {
        on: {
          RESUME: 'running',
          CANCEL: 'cancelled',
          // Its last steps ended after the pause. Until 25 Dec 2026 such a run stayed paused for ever.
          COMPLETE: 'completed',
          FAIL: 'failed',
        },
      },
      completed: {},
      failed: {},
      cancelled: {},
    },
  })
}

// ── Implementation ───────────────────────────────────────────────────────────

/** Create a DAG workflow engine with dependencies, parallel execution, and human-in-the-loop. */
export function taskEngine(config: WorkflowConfig = {}): TaskEngine {
  const { persistence = false } = config
  // A concurrency below 1 counts as 1 and retries below zero count as none, as in Go and Python
  // (6 Dec 2026: retries of -1 made no try at all, and the workflow failed with "Error: undefined"
  // without having run its step).
  const concurrency = (config.concurrency ?? 4) >= 1 ? Math.floor(config.concurrency ?? 4) : 1
  const retries = (config.retries ?? 0) > 0 ? (config.retries ?? 0) : 0

  // Instance-level ID counter
  let _idCounter = 0
  function generateId(): string {
    return `wf_${Date.now()}_${++_idCounter}_${Math.random().toString(36).slice(2, 8)}`
  }

  // Registry of workflow templates
  const templates = new Map<string, StepDefinition[]>()

  // Active workflow runs
  interface WorkflowRun {
    id: string
    name: string
    machine: Machine<Context>
    steps: StepDefinition[]
    stepStatus: Record<string, StepStatus>
    input: Record<string, unknown>
    output?: unknown
    error?: unknown
    createdAt: number
    updatedAt: number
    resolve: (result: Result<unknown, Error>) => void
    // Injection waiters: stepName -> resolve function
    injectionWaiters: Map<string, (data: unknown) => void>
    // Whether the run loop is active
    executing: boolean
    // Guard against double-resolve
    resolved: boolean
  }

  const runs = new Map<string, WorkflowRun>()

  // Persistent store of workflow states
  // One state, no undo history (29 Nov 2026): the store kept every past state by default, and each change copied the whole value, so memory grew with the square of the changes (4,000 events took 98 MB).
  const workflowStore: Store<Record<string, WorkflowStatus>> = store<Record<string, WorkflowStatus>>({}, { maxHistory: 1 })

  // Event emitter
  const engineEmitter: Emitter<TaskEngineEventMap> = emitter<TaskEngineEventMap>()

  /** Safely resolve a workflow run, preventing double-resolve */
  function safeResolve(run: WorkflowRun, result: Result<unknown, Error>): void {
    if (run.resolved) return
    run.resolved = true
    run.resolve(result)
  }

  function getStatus(run: WorkflowRun): WorkflowStatus {
    return {
      id: run.id,
      name: run.name,
      state: run.machine.state() as WorkflowState,
      steps: { ...run.stepStatus },
      input: run.input,
      output: run.output,
      error: run.error,
      createdAt: run.createdAt,
      updatedAt: run.updatedAt,
    }
  }

  function persistRun(run: WorkflowRun): void {
    if (persistence) {
      const status = getStatus(run)
      workflowStore.update(s => ({ ...s, [run.id]: status }))
    }
  }

  /**
   * Execute a single step with retries.
   */
  async function executeStep(
    run: WorkflowRun,
    stepDef: StepDefinition,
    stepResults: Record<string, unknown>,
  ): Promise<void> {
    const stepName = stepDef.name
    const ss = run.stepStatus[stepName]

    // Handle human-in-the-loop steps
    if (stepDef.type === 'human') {
      ss.state = 'waiting'
      run.updatedAt = Date.now()
      run.machine.send('WAIT')
      persistRun(run)
      engineEmitter.emit('waiting', { workflowId: run.id, step: stepName })

      // Wait for injection
      const data = await new Promise<unknown>((resolve) => {
        run.injectionWaiters.set(stepName, resolve)
      })

      ss.result = data
      ss.state = 'completed'
      stepResults[stepName] = data
      run.updatedAt = Date.now()
      run.machine.send('RESUME_RUNNING')
      persistRun(run)
      engineEmitter.emit('step:complete', { workflowId: run.id, step: stepName, result: data })
      return
    }

    // Auto step
    if (!stepDef.fn) {
      throw new Error(`Step '${stepName}' has no function defined`)
    }

    ss.state = 'running'
    run.updatedAt = Date.now()
    persistRun(run)
    engineEmitter.emit('step:start', { workflowId: run.id, step: stepName })

    const maxAttempts = retries + 1
    let lastError: unknown

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      ss.attempts = attempt
      try {
        // Build input from dependent step results
        // The workflow's input and the outputs of the steps this one depends on, as in Go (until
        // 29 Nov 2026 the outputs of every step that had run so far).
        const stepInput: Record<string, unknown> = { ...run.input }
        for (const dep of stepDef.dependsOn ?? []) stepInput[dep] = stepResults[dep]
        const result = await Promise.resolve(stepDef.fn(stepInput))
        ss.state = 'completed'
        ss.result = result
        stepResults[stepName] = result
        run.updatedAt = Date.now()
        persistRun(run)
        engineEmitter.emit('step:complete', { workflowId: run.id, step: stepName, result })
        return
      } catch (e) {
        lastError = e
        // Until 25 Dec 2026 a cancelled workflow went on trying the step.
        if (run.machine.state() === 'cancelled') break
        if (attempt < maxAttempts) {
          // Will retry
          continue
        }
      }
    }

    // All retries exhausted
    ss.state = 'failed'
    ss.error = lastError
    run.updatedAt = Date.now()
    persistRun(run)
    engineEmitter.emit('step:error', { workflowId: run.id, step: stepName, error: lastError })
    throw lastError
  }

  /**
   * Execute a workflow run using DAG scheduling.
   */
  async function executeWorkflow(run: WorkflowRun): Promise<void> {
    run.machine.send('START')
    run.executing = true
    persistRun(run)

    const stepResults: Record<string, unknown> = {}
    const stepMap = new Map(run.steps.map(s => [s.name, s]))
    const layers = topologicalLayers(run.steps)

    try {
      for (const layer of layers) {
        // Check for pause/cancel before each layer
        if (run.machine.state() === 'paused') {
          // Wait for resume
          await new Promise<void>((resolve) => {
            const unsub = run.machine.on('transition', (t) => {
              if (t.to === 'running') {
                unsub()
                resolve()
              } else if (t.to === 'cancelled') {
                unsub()
                resolve()
              }
            })
          })
        }

        if (run.machine.state() === 'cancelled') {
          run.executing = false
          return
        }

        // Run the layer, at most `concurrency` steps at a time (until 29 Nov 2026 the option was
        // read and never used: every step of a layer started at once).
        // Once a step has failed, no other step starts; the ones running finish.
        const queue = [...layer]
        let failure: { reason: unknown } | null = null
        const runNext = async (): Promise<void> => {
          for (let stepName = queue.shift(); stepName !== undefined && failure === null; stepName = queue.shift()) {
            try { await runOne(stepName) } catch (e) { if (failure === null) failure = { reason: e } }
          }
        }
        const runOne = async (stepName: string): Promise<void> => {
          const stepDef = stepMap.get(stepName)!

          // Check if cancelled/paused before starting each step
          const currentState = run.machine.state()
          if (currentState === 'cancelled') return
          if (currentState === 'paused') {
            await new Promise<void>((resolve) => {
              const unsub = run.machine.on('transition', (t) => {
                if (t.to === 'running' || t.to === 'cancelled') {
                  unsub()
                  resolve()
                }
              })
            })
            if (run.machine.state() === 'cancelled') return
          }

          await executeStep(run, stepDef, stepResults)
        }

        // The whole layer ends before the workflow fails, so nothing is still running when the
        // result comes (until 29 Nov 2026 the first failure gave the result while the rest of
        // the layer ran on).
        await Promise.all(Array.from({ length: Math.max(1, Math.min(concurrency, layer.length)) }, () => runNext()))
        if (failure !== null) throw (failure as { reason: unknown }).reason
      }

      // All steps completed
      if (run.machine.state() !== 'cancelled') {
        // Find the last completed step results as output
        const lastLayer = layers[layers.length - 1] ?? []  // a workflow of no steps has none
        const output = lastLayer.length === 1
          ? stepResults[lastLayer[0]]
          : Object.fromEntries(lastLayer.map(n => [n, stepResults[n]]))

        run.output = output
        run.machine.send('COMPLETE')
        run.updatedAt = Date.now()
        persistRun(run)
        engineEmitter.emit('workflow:complete', { workflowId: run.id, output })
        safeResolve(run, ok(output))
      }
    } catch (e) {
      if (run.machine.state() !== 'cancelled') {
        run.error = e
        run.machine.send('FAIL')
        run.updatedAt = Date.now()
        persistRun(run)
        engineEmitter.emit('workflow:failed', { workflowId: run.id, error: e })
        safeResolve(run, err(e instanceof Error ? e : new Error(String(e))))
      }
    } finally {
      run.executing = false
    }
  }

  const engine: TaskEngine = {
    define(name: string, steps: StepDefinition[]): void {
      validateDAG(steps)
      templates.set(name, steps)
    },

    run(name: string, input: Record<string, unknown>): Promise<Result<unknown, Error>> {
      const steps = templates.get(name)
      if (!steps) {
        return Promise.resolve(err(new Error(`Workflow '${name}' is not defined`)))
      }

      return new Promise<Result<unknown, Error>>((resolve) => {
        const id = generateId()
        const now = Date.now()

        const stepStatus: Record<string, StepStatus> = {}
        for (const step of steps) {
          stepStatus[step.name] = {
            name: step.name,
            state: 'pending',
            attempts: 0,
          }
        }

        const run: WorkflowRun = {
          id,
          name,
          machine: createWorkflowMachine(),
          steps: [...steps],
          stepStatus,
          input,
          createdAt: now,
          updatedAt: now,
          resolve,
          injectionWaiters: new Map(),
          executing: false,
          resolved: false,
        }

        runs.set(id, run)
        persistRun(run)

        // Start execution asynchronously
        void executeWorkflow(run)
      })
    },

    runId(id: string): WorkflowStatus | undefined {
      const run = runs.get(id)
      if (!run) {
        // Check persistent store
        if (persistence) {
          const stored = workflowStore.get()
          return stored[id]
        }
        return undefined
      }
      return getStatus(run)
    },

    pause(id: string): void {
      const run = runs.get(id)
      if (!run) return
      run.machine.send('PAUSE')
      run.updatedAt = Date.now()
      persistRun(run)
    },

    resume(id: string): void {
      const run = runs.get(id)
      if (!run) return
      run.machine.send('RESUME')
      run.updatedAt = Date.now()
      persistRun(run)
    },

    cancel(id: string): void {
      const run = runs.get(id)
      if (!run) return
      run.machine.send('CANCEL')
      run.updatedAt = Date.now()
      persistRun(run)
      // Resolve with error (safe against double-resolve from executeWorkflow)
      safeResolve(run, err(new Error('Workflow cancelled')))
    },

    inject(id: string, stepName: string, data: unknown): void {
      const run = runs.get(id)
      if (!run) throw new Error(`Workflow '${id}' not found`)

      const waiter = run.injectionWaiters.get(stepName)
      if (!waiter) throw new Error(`Step '${stepName}' is not waiting for input in workflow '${id}'`)

      run.injectionWaiters.delete(stepName)
      waiter(data)
    },

    list(filter?: Partial<{ name: string; state: WorkflowState }>): WorkflowStatus[] {
      const all: WorkflowStatus[] = []
      for (const run of runs.values()) {
        all.push(getStatus(run))
      }

      if (!filter) return all

      return all.filter(ws => {
        if (filter.name && ws.name !== filter.name) return false
        if (filter.state && ws.state !== filter.state) return false
        return true
      })
    },

    on<E extends EngineEventName>(event: E, fn: (data: TaskEngineEventMap[E]) => void): Unsubscribe {
      return engineEmitter.on(event as string & E, fn as (data: TaskEngineEventMap[typeof event]) => void)
    },
  }

  return engine
}

export default taskEngine
