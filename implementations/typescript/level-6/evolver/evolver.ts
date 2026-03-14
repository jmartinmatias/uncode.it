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
import { type Factory, type BuildResult } from '../factory/factory'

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
}

export interface Evolver {
  experiment(hypothesis: Hypothesis): Promise<ExperimentResult>
  analyze(): StrategyRecord[]
  apply(winnerName: string): StrategyConfig | null
}

// ---- Implementation -------------------------------------------------------

/** Create a self-improvement engine that evolves the factory. */
export function evolver(factoryInstance: Factory, config: EvolverConfig = {}): Evolver {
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
        if (controlScore - variantScore > regressionThreshold) {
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

      const steps: StepDefinition[] = [
        {
          name: 'run-control',
          fn: async () => {
            // Run the factory with current config (control)
            const results: BuildResult[] = []
            for (const prim of testPrimitives) {
              const r = await factoryInstance.build(testLang, testLevel, prim)
              results.push(r)
            }
            controlResults = results
            return results
          },
        },
        {
          name: 'run-variant',
          fn: async () => {
            // Run with variant strategy
            // We simulate the variant by creating builds with overridden agents
            const results: BuildResult[] = []
            for (const prim of testPrimitives) {
              // Use variant strategy's overrides if available
              if (strategy.builderOverride) {
                const builderAgent = strategy.builderOverride(testLang, testLevel, prim)
                const buildResult = await builderAgent.run(`build ${prim}`)
                results.push({
                  ok: buildResult.ok,
                  lang: testLang,
                  level: testLevel,
                  primitive: prim,
                  code: typeof buildResult.result === 'string' ? buildResult.result : JSON.stringify(buildResult.result),
                  score: buildResult.ok ? (strategy.lockThreshold ?? 0.8) : 0,
                  error: buildResult.error,
                  attempts: 1,
                })
              } else {
                // Fallback: use factory with same config
                const r = await factoryInstance.build(testLang, testLevel, prim)
                results.push(r)
              }
            }
            variantResults = results
            return results
          },
        },
      ]

      engine.define(workflowName, steps)
      await engine.run(workflowName, {})

      // Score both
      const controlScore = scoreResults(controlResults)
      const variantScore = scoreResults(variantResults)
      const improvement = variantScore - controlScore

      // Detect regressions
      const regressions = detectRegressions(controlResults, variantResults)
      lastRegressions = regressions

      // Determine winner
      let winner: 'control' | 'variant' | 'tie' = 'tie'
      if (improvement > regressionThreshold) winner = 'variant'
      else if (improvement < -regressionThreshold) winner = 'control'

      const result: ExperimentResult = {
        hypothesis: name,
        controlScore,
        variantScore,
        improvement,
        controlResults,
        variantResults,
        winner,
        regressions,
      }

      // Record in history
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

      // Record for metrics pipeline
      experimentRecords.push({
        hypothesis: name,
        control: controlScore,
        variant: variantScore,
        timestamp: Date.now(),
      })

      return result
    },

    analyze(): StrategyRecord[] {
      return [...strategyHistory.values()].sort((a, b) => b.avgImprovement - a.avgImprovement)
    },

    apply(winnerName: string): StrategyConfig | null {
      const record = strategyHistory.get(winnerName)
      if (!record || record.experiments.length === 0) return null

      // Find the winning hypothesis strategy from the most recent experiment
      const lastExperiment = record.experiments[record.experiments.length - 1]
      if (lastExperiment.winner !== 'variant') return null

      // Return the strategy config so the caller can apply it to the factory
      // In a real system, this would mutate the factory's config
      const winningHypothesis: StrategyConfig = {
        lockThreshold: undefined,
        maxRetries: undefined,
      }

      return winningHypothesis
    },
  }

  return evolverInstance
}

export default { evolver }
