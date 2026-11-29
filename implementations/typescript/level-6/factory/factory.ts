/**
 * factory --- Level 6 Primitive
 *
 * The dark factory runtime. Reads specs, invokes builders (L5 agents),
 * runs council evaluation, retries on failure, locks on success,
 * and progresses through levels autonomously.
 *
 * Composes from:
 *   - Level-5 agent              (builder + evaluator agents)
 *   - Level-4 task-engine        (level progression DAG)
 *   - Level-4 event-bus          (build events, notifications)
 *   - Level-4 data-pipeline      (spec -> code flow)
 */

import { agent, type Agent, type AgentConfig, type ToolConfig } from '../../level-5/agent/agent'
import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'
import { dataPipeline, type DataPipeline, type DataPipelineConfig } from '../../level-4/data-pipeline/data-pipeline'

// ---- Types ----------------------------------------------------------------

export type BuildState = 'pending' | 'building' | 'evaluating' | 'locked' | 'failed' | 'retrying'

export interface PrimitiveState {
  lang: string
  level: number
  primitive: string
  state: BuildState
  attempts: number
  lastError?: string
  code?: string
  score?: number
}

export interface BuildResult {
  ok: boolean
  lang: string
  level: number
  primitive: string
  code?: string
  score?: number
  error?: string
  attempts: number
}

export interface FactoryConfig {
  /** Languages to target. */
  languages: string[]
  /** Levels to build (e.g. [0,1,2,3,4,5]). */
  levels: number[]
  /** Primitives per level. */
  primitives: Record<number, string[]>
  /** Tries after the first, per build: a build tries maxRetries + 1 times. Default 3. */
  maxRetries?: number
  /** Builder agent config factory -- produces an agent for a given lang/level/primitive. */
  builderAgent?: (lang: string, level: number, primitive: string) => Agent
  /** Evaluator agent config factory. */
  evaluatorAgent?: (lang: string, level: number, primitive: string) => Agent
  /** Spec reader -- returns the spec text for a given level/primitive. */
  readSpec?: (level: number, primitive: string) => string
  /** Lock threshold score (0-1). Default 0.8. */
  lockThreshold?: number
}

export interface FactoryEventMap {
  'build:start': { lang: string; level: number; primitive: string }
  'build:success': { lang: string; level: number; primitive: string; score: number }
  'build:fail': { lang: string; level: number; primitive: string; error: string }
  'build:retry': { lang: string; level: number; primitive: string; attempt: number }
  'build:lock': { lang: string; level: number; primitive: string }
  'level:complete': { lang: string; level: number }
  'factory:complete': {}
}

type FactoryEventName = keyof FactoryEventMap
type Unsubscribe = () => void

export interface Factory {
  build(lang: string, level: number, primitive: string): Promise<BuildResult>
  buildLevel(lang: string, level: number): Promise<BuildResult[]>
  buildAll(): Promise<BuildResult[]>
  status(): Record<string, PrimitiveState>
  on<E extends FactoryEventName>(event: E, fn: (data: FactoryEventMap[E]) => void): Unsubscribe
}

// ---- Helpers --------------------------------------------------------------

function stateKey(lang: string, level: number, primitive: string): string {
  return `${lang}:L${level}:${primitive}`
}

function defaultBuilderAgent(lang: string, level: number, primitive: string): Agent {
  return agent({
    name: `builder-${lang}-L${level}-${primitive}`,
    tools: [
      {
        name: 'generate',
        description: `Generate ${primitive} code for ${lang} at level ${level}`,
        execute: (input) => {
          const spec = input.spec as string ?? ''
          return `// Generated ${primitive} for ${lang} L${level}\n// Spec: ${spec}\nexport function ${primitive}() { return {} }`
        },
      },
    ],
    planner: {
      plan: (_task, _tools) => [
        { name: 'generate', tool: 'generate', input: { spec: _task } },
      ],
    },
  })
}

function defaultEvaluatorAgent(lang: string, level: number, primitive: string): Agent {
  return agent({
    name: `evaluator-${lang}-L${level}-${primitive}`,
    tools: [
      {
        name: 'evaluate',
        description: 'Evaluate generated code against spec',
        execute: (input) => {
          const code = input.code as string ?? ''
          // Default evaluator: check code is non-empty and contains the primitive name
          const hasContent = code.length > 10
          const hasPrimitiveName = code.toLowerCase().includes(primitive.toLowerCase())
          const score = (hasContent ? 0.5 : 0) + (hasPrimitiveName ? 0.5 : 0)
          return { score, feedback: score < 0.8 ? 'Code needs more substance' : 'Looks good' }
        },
      },
    ],
    planner: {
      plan: () => [
        { name: 'evaluate', tool: 'evaluate', input: {} },
      ],
    },
  })
}

// ---- Implementation -------------------------------------------------------

/** Create the dark factory runtime -- the autonomous build system. */
export function factory(config: FactoryConfig): Factory {
  const {
    languages,
    levels,
    primitives,
    maxRetries = 3,
    builderAgent: createBuilder = defaultBuilderAgent,
    evaluatorAgent: createEvaluator = defaultEvaluatorAgent,
    readSpec = (_level, _prim) => `Implement ${_prim}`,
    lockThreshold = 0.8,
  } = config

  // L4: Event bus for build events
  const bus: EventBus = eventBus({ persistent: true })

  // L4: Task engine for level progression DAG
  const engine: TaskEngine = taskEngine({ retries: 0 })

  // State tracking
  const stateMap = new Map<string, PrimitiveState>()

  // Initialize state for all primitives
  for (const lang of languages) {
    for (const level of levels) {
      const prims = primitives[level] ?? []
      for (const prim of prims) {
        const key = stateKey(lang, level, prim)
        stateMap.set(key, {
          lang,
          level,
          primitive: prim,
          state: 'pending',
          attempts: 0,
        })
      }
    }
  }

  // Event handlers
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends FactoryEventName>(event: E, data: FactoryEventMap[E]): void {
    bus.publish(`factory:${event}`, data)
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call that emitted.
      for (const h of [...handlers]) {
        try { h(data) } catch { /* dropped, as the emitter does without onError */ }
      }
    }
  }

  // Build a single primitive with retry loop
  async function buildPrimitive(lang: string, level: number, primitive: string): Promise<BuildResult> {
    const key = stateKey(lang, level, primitive)
    const state = stateMap.get(key)!

    // Already locked -- skip
    if (state.state === 'locked') {
      return {
        ok: true,
        lang,
        level,
        primitive,
        code: state.code,
        score: state.score,
        attempts: state.attempts,
      }
    }

    const spec = readSpec(level, primitive)
    // The rules proved in Lean (Level6.lean, `factory_*`): a build tries at most maxRetries + 1
    // times, locks at the first try that reaches lockThreshold, and fails only when every try was
    // used. Until 29 Nov 2026 maxRetries counted the tries (3 tries, not 3 retries), and an
    // evaluation that gave no score counted as 0.5.
    const tries = maxRetries + 1

    for (let attempt = 1; attempt <= tries; attempt++) {
      state.attempts = attempt
      state.state = attempt > 1 ? 'retrying' : 'building'

      if (attempt > 1) {
        emit('build:retry', { lang, level, primitive, attempt })
      } else {
        emit('build:start', { lang, level, primitive })
      }

      try {
        // Phase 1: Build using builder agent
        const builder = createBuilder(lang, level, primitive)
        const buildResult = await builder.run(`${spec} [lang=${lang}] [level=${level}] [attempt=${attempt}]`)

        if (!buildResult.ok) {
          throw new Error(buildResult.error ?? 'Build agent failed')
        }

        const code = typeof buildResult.result === 'string'
          ? buildResult.result
          : JSON.stringify(buildResult.result)

        // Phase 2: Evaluate using evaluator agent
        state.state = 'evaluating'
        const evaluator = createEvaluator(lang, level, primitive)
        const evalResult = await evaluator.run(`evaluate code: ${code}`)

        let score = 0
        if (evalResult.ok && evalResult.result) {
          const evalData = evalResult.result as Record<string, unknown>
          score = typeof evalData.score === 'number' ? evalData.score : 0
        }

        state.code = code
        state.score = score

        // Phase 3: Lock or retry
        if (score >= lockThreshold) {
          state.state = 'locked'
          emit('build:success', { lang, level, primitive, score })
          emit('build:lock', { lang, level, primitive })
          return { ok: true, lang, level, primitive, code, score, attempts: attempt }
        }

        // Score too low -- retry if possible
        if (attempt === tries) {
          state.state = 'failed'
          const error = `Score ${score.toFixed(2)} below threshold ${lockThreshold}`
          state.lastError = error
          emit('build:fail', { lang, level, primitive, error })
          return { ok: false, lang, level, primitive, code, score, error, attempts: attempt }
        }
      } catch (e) {
        const error = e instanceof Error ? e.message : String(e)
        state.lastError = error

        if (attempt === tries) {
          state.state = 'failed'
          emit('build:fail', { lang, level, primitive, error })
          return { ok: false, lang, level, primitive, error, attempts: attempt }
        }
      }
    }

    // Should not reach here
    state.state = 'failed'
    return { ok: false, lang, level, primitive, error: 'Exhausted retries', attempts: tries }
  }

  // Build spec->code data pipeline for a given lang/level
  function createSpecPipeline(lang: string, level: number): DataPipeline {
    const prims = primitives[level] ?? []
    let index = 0

    return dataPipeline({
      sources: {
        specs: {
          extract: () => {
            if (index >= prims.length) return []
            const prim = prims[index++]
            return [{ lang, level, primitive: prim, spec: readSpec(level, prim) }]
          },
        },
      },
      stages: [
        {
          name: 'parse-spec',
          transform: (record: unknown) => {
            const r = record as { lang: string; level: number; primitive: string; spec: string }
            return { ...r, parsed: true }
          },
        },
      ],
      destinations: {
        buildQueue: {
          load: async (records: unknown[]) => {
            for (const record of records) {
              const r = record as { lang: string; level: number; primitive: string }
              bus.publish('pipeline:spec-ready', r)
            }
          },
        },
      },
      errorPolicy: 'skip',
    })
  }

  const factoryInstance: Factory = {
    async build(lang: string, level: number, primitive: string): Promise<BuildResult> {
      return buildPrimitive(lang, level, primitive)
    },

    async buildLevel(lang: string, level: number): Promise<BuildResult[]> {
      const prims = primitives[level] ?? []
      if (prims.length === 0) return []

      // Build level progression as a DAG via task engine
      const workflowName = `build-${lang}-L${level}-${Date.now()}`
      const steps: StepDefinition[] = prims.map(prim => ({
        name: `build-${prim}`,
        fn: async () => buildPrimitive(lang, level, prim),
      }))

      engine.define(workflowName, steps)
      const result = await engine.run(workflowName, { lang, level })

      // Collect results from state
      const results: BuildResult[] = prims.map(prim => {
        const key = stateKey(lang, level, prim)
        const state = stateMap.get(key)!
        return {
          ok: state.state === 'locked',
          lang,
          level,
          primitive: prim,
          code: state.code,
          score: state.score,
          error: state.lastError,
          attempts: state.attempts,
        }
      })

      // Check if all locked
      if (results.every(r => r.ok)) {
        emit('level:complete', { lang, level })
      }

      return results
    },

    async buildAll(): Promise<BuildResult[]> {
      const allResults: BuildResult[] = []

      // Process levels in order (each level depends on the previous): for each language, a level
      // that is not all locked stops the levels above it. Until 29 Nov 2026 every level was built
      // whatever happened below it.
      const stopped = new Set<string>()
      for (const level of [...levels].sort((a, b) => a - b)) {
        for (const lang of languages) {
          if (stopped.has(lang)) continue
          const results = await factoryInstance.buildLevel(lang, level)
          allResults.push(...results)
          if (!results.every((r) => r.ok)) stopped.add(lang)
        }
      }

      emit('factory:complete', {})
      return allResults
    },

    status(): Record<string, PrimitiveState> {
      const result: Record<string, PrimitiveState> = {}
      for (const [key, state] of stateMap) {
        result[key] = { ...state }
      }
      return result
    },

    on<E extends FactoryEventName>(event: E, fn: (data: FactoryEventMap[E]) => void): Unsubscribe {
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

  return factoryInstance
}

export default { factory }
