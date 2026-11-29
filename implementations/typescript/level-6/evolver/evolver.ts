/**
 * evolver --- Level 6 Primitive
 *
 * Self-improvement engine. Forks build strategies, runs A/B experiments,
 * measures compound effects, selects winners, and updates factory config.
 *
 * Composes from:
 *   - Level-6 factory          (the system being optimized)
 *   - Level-5 agent            (strategy exploration)
 *   - Level-4 task-engine      (experiment orchestration)
 *   - Level-4 data-pipeline    (metrics collection and analysis)
 *   - Level-4 bug-detector     (regression detection after optimization)
 */

import { agent, type Agent, type ToolConfig } from '../../level-5/agent/agent'
import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'
import { dataPipeline, type DataPipeline, type DataPipelineConfig } from '../../level-4/data-pipeline/data-pipeline'
import { bugDetector, type BugDetector, type DetectionRule } from '../../level-4/bug-detector/bug-detector'
import { factory as makeFactory, type Factory, type BuildResult, type FactoryConfig } from '../factory/factory'

// ---- Types ----------------------------------------------------------------

export interface Hypothesis {
  name: string
  description: string
  /** The strategy variant to apply: modifies factory behavior. */
  strategy: StrategyConfig
}

export interface StrategyConfig {
  /** Builder override: custom agent factory. */
  builderOverride?: (lang: string, level: number, primitive: string) => Agent
  /** Evaluator override. */
  evaluatorOverride?: (lang: string, level: number, primitive: string) => Agent
  /** Max retries override. */
  maxRetries?: number
  /** Lock threshold override. */
  lockThreshold?: number
}

export interface ExperimentResult {
  hypothesis: string
  controlScore: number
  variantScore: number
  improvement: number   // positive = variant is better
  controlResults: BuildResult[]
  variantResults: BuildResult[]
  winner: 'control' | 'variant' | 'tie'
  regressions: string[]
}

export interface StrategyRecord {
  name: string
  experiments: ExperimentResult[]
  winRate: number
  avgImprovement: number
}

export interface EvolverConfig {
  /** Language and level/primitive to test on. */
  testLang?: string
  testLevel?: number
  testPrimitives?: string[]
  /** Regression detection sensitivity. Default 0.1. */
  regressionThreshold?: number
  /**
   * The factory's config (added 29 Nov 2026). With it, the control and the variant are built by
   * fresh factories, the variant's with the hypothesis's overrides; without it the control is the
   * given factory and a variant can be built only through its builder override.
   */
  factoryConfig?: FactoryConfig
}

export interface Evolver {
  experiment(hypothesis: Hypothesis): Promise<ExperimentResult>
  /** Score an experiment whose builds were made, and keep it in the history (added 29 Nov 2026). */
  record(hypothesis: Hypothesis, controlResults: BuildResult[], variantResults: BuildResult[]): ExperimentResult
  analyze(): StrategyRecord[]
  apply(winnerName: string): StrategyConfig | null
}

// ---- Implementation -------------------------------------------------------

/** Create a self-improvement engine that evolves the factory. */
// Scores are compared with this slack, so a difference that is the threshold up to float rounding
// is a tie.
const EPS = 1e-9

export function evolver(factoryInstance: Factory, config: EvolverConfig = {}): Evolver {
  const strategies = new Map<string, StrategyConfig>()
  const {
    testLang = 'typescript',
    testLevel = 0,
    testPrimitives = ['test-primitive'],
    regressionThreshold = 0.1,
  } = config

  // L4: Task engine for experiment orchestration
  const engine: TaskEngine = taskEngine()

  // Strategy history
  const strategyHistory = new Map<string, StrategyRecord>()

  // L5: Strategy exploration agent
  const explorerAgent: Agent = agent({
    name: 'strategy-explorer',
    tools: [
      {
        name: 'analyze-results',
        description: 'Analyze experiment results for patterns',
        execute: (input) => {
          const records = input.records as StrategyRecord[] ?? []
          if (records.length === 0) return { recommendation: 'No data yet' }

          const sorted = [...records].sort((a, b) => b.avgImprovement - a.avgImprovement)
          return {
            bestStrategy: sorted[0]?.name,
            avgImprovement: sorted[0]?.avgImprovement,
            recommendation: sorted[0]?.avgImprovement > 0
              ? `Apply strategy "${sorted[0].name}" (avg improvement: ${(sorted[0].avgImprovement * 100).toFixed(1)}%)`
              : 'No strategies show consistent improvement',
          }
        },
      },
    ],
    planner: {
      plan: () => [{ name: 'analyze', tool: 'analyze-results', input: {} }],
    },
  })

  // Score a set of build results
  function scoreResults(results: BuildResult[]): number {
    if (results.length === 0) return 0
    const totalScore = results.reduce((sum, r) => sum + (r.score ?? (r.ok ? 1 : 0)), 0)
    return totalScore / results.length
  }

  // Detect regressions between control and variant
  function detectRegressions(control: BuildResult[], variant: BuildResult[]): string[] {
    const regressions: string[] = []
    for (const cr of control) {
      const vr = variant.find(v => v.primitive === cr.primitive)
      if (vr) {
        const controlScore = cr.score ?? (cr.ok ? 1 : 0)
        const variantScore = vr.score ?? (vr.ok ? 1 : 0)
        if (controlScore - variantScore > regressionThreshold + EPS) {
          regressions.push(
            `Regression in ${cr.primitive}: ${(controlScore * 100).toFixed(0)}% -> ${(variantScore * 100).toFixed(0)}%`
          )
        }
      }
    }
    return regressions
  }

  // L4: Bug detector for regression monitoring
  let lastRegressions: string[] = []
  const regressionDetector: BugDetector = bugDetector(
    {
      type: 'custom',
      probe: async () => ({
        value: lastRegressions.length,
        responseMs: 0,
        timestamp: Date.now(),
        metadata: { regressions: lastRegressions },
      }),
    },
    [
      {
        name: 'regression-detected',
        check: (reading) => (reading.value as number) > 0,
        severity: 'warn',
      },
    ],
    (_alert) => {
      // Alert handler -- factory owner gets notified of regressions
    },
    { intervalMs: 60000 },
  )

  // Metrics pipeline
  const experimentRecords: Array<{ hypothesis: string; control: number; variant: number; timestamp: number }> = []

  function createMetricsPipeline(): DataPipeline {
    let index = 0
    return dataPipeline({
      sources: {
        experiments: {
          extract: () => {
            if (index >= experimentRecords.length) return []
            const record = experimentRecords[index++]
            return [record]
          },
        },
      },
      stages: [
        {
          name: 'compute-delta',
          transform: (record: unknown) => {
            const r = record as { hypothesis: string; control: number; variant: number; timestamp: number }
            return { ...r, delta: r.variant - r.control }
          },
        },
      ],
      destinations: {
        store: {
          load: async () => {
            // Metrics stored in-memory via strategyHistory
          },
        },
      },
      errorPolicy: 'skip',
    })
  }

  const evolverInstance: Evolver = {
    async experiment(hypothesis: Hypothesis): Promise<ExperimentResult> {
      const { name, strategy } = hypothesis

      // Orchestrate A/B test via task engine
      const workflowName = `experiment-${name}-${Date.now()}`

      let controlResults: BuildResult[] = []
      let variantResults: BuildResult[] = []

      // The control and the variant. Until 29 Nov 2026 a variant with a builder override was never
      // evaluated (any build that ran scored the lock threshold, 0.8), its evaluator override was
      // ignored, and a variant without one was the control again (the factory skips locked bricks).
      const buildAll = async (f: Factory) => {
        const out: BuildResult[] = []
        for (const prim of testPrimitives) out.push(await f.build(testLang, testLevel, prim))
        return out
      }
      const fc = config.factoryConfig
      const variantFactory = fc ? makeFactory({
        ...fc,
        ...(strategy.builderOverride ? { builderAgent: strategy.builderOverride } : {}),
        ...(strategy.evaluatorOverride ? { evaluatorAgent: strategy.evaluatorOverride } : {}),
        ...(strategy.maxRetries !== undefined ? { maxRetries: strategy.maxRetries } : {}),
        ...(strategy.lockThreshold !== undefined ? { lockThreshold: strategy.lockThreshold } : {}),
      }) : null
      const steps: StepDefinition[] = [
        {
          name: 'run-control',
          fn: async () => {
            controlResults = await buildAll(fc ? makeFactory(fc) : factoryInstance)
            return controlResults
          },
        },
        {
          name: 'run-variant',
          fn: async () => {
            if (variantFactory) {
              variantResults = await buildAll(variantFactory)
              return variantResults
            }
            if (!strategy.builderOverride) {
              // Without factoryConfig and a builder override the strategy cannot be applied: the
              // variant is the given factory's build again (give factoryConfig to test the strategy).
              variantResults = await buildAll(factoryInstance)
              return variantResults
            }
            const results: BuildResult[] = []
            for (const prim of testPrimitives) {
              const built = await strategy.builderOverride(testLang, testLevel, prim).run(`build ${prim}`)
              const code = typeof built.result === 'string' ? built.result : JSON.stringify(built.result)
              let score: number | undefined
              if (built.ok && strategy.evaluatorOverride) {
                const evaluated = await strategy.evaluatorOverride(testLang, testLevel, prim).run(`evaluate code: ${code}`)
                const s = evaluated.ok ? (evaluated.result as { score?: unknown } | undefined)?.score : undefined
                score = typeof s === 'number' ? s : 0
              }
              results.push({ ok: built.ok, lang: testLang, level: testLevel, primitive: prim, code, score, error: built.error, attempts: 1 })
            }
            variantResults = results
            return results
          },
        },
      ]

      engine.define(workflowName, steps)
      const run = await engine.run(workflowName, {})
      if (run.kind === 'err') throw run.error instanceof Error ? run.error : new Error(String(run.error))
      return evolverInstance.record(hypothesis, controlResults, variantResults)
    },

    record(hypothesis: Hypothesis, controlResults: BuildResult[], variantResults: BuildResult[]): ExperimentResult {
      const { name } = hypothesis
      const controlScore = scoreResults(controlResults)
      const variantScore = scoreResults(variantResults)
      const improvement = variantScore - controlScore
      const regressions = detectRegressions(controlResults, variantResults)
      lastRegressions = regressions

      // The rules proved in Lean (Level6.lean, `evolver_*`): the variant wins only by more than the
      // threshold, the control likewise, else a tie; with a slack for float rounding (until 29 Nov
      // 2026, 0.8 - 0.7 = 0.10000000000000009 was a win at a threshold of 0.1).
      let winner: 'control' | 'variant' | 'tie' = 'tie'
      if (improvement > regressionThreshold + EPS) winner = 'variant'
      else if (improvement < -regressionThreshold - EPS) winner = 'control'

      const result: ExperimentResult = {
        hypothesis: name, controlScore, variantScore, improvement, controlResults, variantResults, winner, regressions,
      }
      strategies.set(name, hypothesis.strategy)

      const existing = strategyHistory.get(name)
      if (existing) {
        existing.experiments.push(result)
        const wins = existing.experiments.filter(e => e.winner === 'variant').length
        existing.winRate = wins / existing.experiments.length
        existing.avgImprovement = existing.experiments.reduce((s, e) => s + e.improvement, 0) / existing.experiments.length
      } else {
        strategyHistory.set(name, {
          name,
          experiments: [result],
          winRate: winner === 'variant' ? 1 : 0,
          avgImprovement: improvement,
        })
      }

      experimentRecords.push({ hypothesis: name, control: controlScore, variant: variantScore, timestamp: Date.now() })
      return result
    },

    analyze(): StrategyRecord[] {
      // Best first; equal ones (up to float rounding) in the order they were first tried.
      return [...strategyHistory.values()].sort((a, b) => {
        const d = b.avgImprovement - a.avgImprovement
        return Math.abs(d) <= EPS ? 0 : d
      })
    },

    apply(winnerName: string): StrategyConfig | null {
      const record = strategyHistory.get(winnerName)
      if (!record || record.experiments.length === 0) return null

      // Find the winning hypothesis strategy from the most recent experiment
      const lastExperiment = record.experiments[record.experiments.length - 1]
      if (lastExperiment.winner !== 'variant') return null

      // The hypothesis's own strategy (until 29 Nov 2026 an empty config, whatever had won).
      return strategies.get(winnerName) ?? null
    },
  }

  return evolverInstance
}

export default { evolver }
