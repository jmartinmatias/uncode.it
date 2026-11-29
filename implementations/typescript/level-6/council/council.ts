/**
 * council --- Level 6 Primitive
 *
 * The 5-agent evaluation engine. Each council member is an L5 agent
 * with a specialized lens (correctness, style, completeness, performance,
 * composability). Produces scores and synthesizes feedback for retry.
 *
 * Composes from:
 *   - Level-5 agent        (each council member is an agent with a specialized lens)
 *   - Level-4 task-engine  (parallel evaluation workflow)
 *   - Level-4 event-bus    (score aggregation)
 */

import { agent, type Agent, type ToolConfig } from '../../level-5/agent/agent'
import { taskEngine, type TaskEngine, type StepDefinition } from '../../level-4/task-engine/task-engine'
import { eventBus, type EventBus } from '../../level-4/event-bus/event-bus'

// ---- Types ----------------------------------------------------------------

export type CouncilLens = 'correctness' | 'style' | 'completeness' | 'performance' | 'composability'

export interface LensScore {
  lens: CouncilLens
  score: number        // 0-1
  feedback: string
  pass: boolean
}

export interface EvaluationResult {
  scores: LensScore[]
  aggregate: number    // weighted average 0-1
  pass: boolean
  feedback: string     // synthesized feedback for retry
}

export interface CouncilMemberConfig {
  lens: CouncilLens
  /** Weight for this lens in aggregate scoring. Default 1. */
  weight?: number
  /** Pass threshold for this lens (added 29 Nov 2026). Default: the council's lensThreshold. */
  threshold?: number
  /** Custom evaluation function. Overrides the default. */
  evaluate?: (code: string, spec: string, lang: string) => LensScore | Promise<LensScore>
}

export interface CouncilConfig {
  /** Pass threshold for each individual lens. Default 0.6. */
  lensThreshold?: number
  /** Pass threshold for aggregate score. Default 0.7. */
  aggregateThreshold?: number
  /** Pass only when every lens passes, whatever the aggregate (added 29 Nov 2026). */
  requireUnanimous?: boolean
  /** Custom members. If not provided, all 5 default lenses are used. */
  members?: CouncilMemberConfig[]
}

export interface Council {
  evaluate(code: string, spec: string, lang: string): Promise<EvaluationResult>
  synthesize(scores: LensScore[]): string
}

// ---- Default lens evaluators ----------------------------------------------

function defaultCorrectnessEval(code: string, spec: string, _lang: string): LensScore {
  // Heuristic: check if code references key terms from the spec
  const specWords = spec.toLowerCase().split(/\s+/).filter(w => w.length > 3)
  const codeLC = code.toLowerCase()
  const matched = specWords.filter(w => codeLC.includes(w)).length
  const ratio = specWords.length > 0 ? matched / specWords.length : 0.5
  const score = Math.min(1, ratio + (code.length > 20 ? 0.3 : 0))
  return {
    lens: 'correctness',
    score,
    feedback: score < 0.6 ? 'Code does not implement spec requirements' : 'Spec requirements addressed',
    pass: score >= 0.6,
  }
}

function defaultStyleEval(code: string, _spec: string, _lang: string): LensScore {
  // Heuristic: check for common style indicators
  const hasExport = /export\s/.test(code)
  const hasTypes = /:\s*(string|number|boolean|Record|Array|void|unknown)/.test(code)
  const hasComments = /\/\/|\/\*/.test(code)
  const hasFunctions = /function\s|=>/.test(code)
  const indicators = [hasExport, hasTypes, hasComments, hasFunctions]
  const score = indicators.filter(Boolean).length / indicators.length
  return {
    lens: 'style',
    score,
    feedback: score < 0.6 ? 'Code lacks proper structure: exports, types, or documentation' : 'Style acceptable',
    pass: score >= 0.6,
  }
}

function defaultCompletenessEval(code: string, spec: string, _lang: string): LensScore {
  // Heuristic: code size relative to spec complexity
  const specComplexity = spec.split(/\s+/).length
  const codeSize = code.split('\n').length
  const ratio = specComplexity > 0 ? codeSize / specComplexity : 1
  const score = Math.min(1, ratio * 0.5 + (code.length > 50 ? 0.3 : 0))
  return {
    lens: 'completeness',
    score,
    feedback: score < 0.6 ? 'Implementation appears incomplete' : 'Implementation covers spec scope',
    pass: score >= 0.6,
  }
}

function defaultPerformanceEval(code: string, _spec: string, _lang: string): LensScore {
  // Heuristic: check for obvious performance anti-patterns
  const hasNestedLoops = /for.*\{[^}]*for.*\{/.test(code)
  const hasRecursion = /function\s+(\w+).*\{[^}]*\1\s*\(/.test(code)
  const hasLargeAlloc = /new Array\(\d{5,}\)/.test(code)
  const issues = [hasNestedLoops, hasRecursion, hasLargeAlloc].filter(Boolean).length
  const score = Math.max(0, 1 - issues * 0.3)
  return {
    lens: 'performance',
    score,
    feedback: score < 0.6 ? 'Performance concerns detected' : 'No obvious performance issues',
    pass: score >= 0.6,
  }
}

function defaultComposabilityEval(code: string, _spec: string, _lang: string): LensScore {
  // Heuristic: check for composability indicators
  const hasExport = /export\s/.test(code)
  const hasInterface = /interface\s/.test(code)
  const hasType = /type\s+\w+/.test(code)
  const hasPureFn = /function\s+\w+\s*\(.*\).*\{/.test(code)
  const noGlobalState = !/let\s+\w+\s*=/.test(code) || /const\s+\w+/.test(code)
  const indicators = [hasExport, hasInterface || hasType, hasPureFn, noGlobalState]
  const score = indicators.filter(Boolean).length / indicators.length
  return {
    lens: 'composability',
    score,
    feedback: score < 0.6 ? 'Code lacks composable structure: add exports, types, or pure functions' : 'Good composability',
    pass: score >= 0.6,
  }
}

const DEFAULT_EVALUATORS: Record<CouncilLens, (code: string, spec: string, lang: string) => LensScore> = {
  correctness: defaultCorrectnessEval,
  style: defaultStyleEval,
  completeness: defaultCompletenessEval,
  performance: defaultPerformanceEval,
  composability: defaultComposabilityEval,
}

const ALL_LENSES: CouncilLens[] = ['correctness', 'style', 'completeness', 'performance', 'composability']

// ---- Implementation -------------------------------------------------------

// Scores are compared with this slack, so a score that is its threshold up to float rounding passes.
const EPS = 1e-9

/** A score held between 0 and 1; anything that is not a number, or NaN, is 0. */
function held(score: unknown): number {
  if (typeof score !== 'number' || Number.isNaN(score)) return 0
  return Math.min(1, Math.max(0, score))
}

/** Create a 5-agent evaluation council. */
export function council(config: CouncilConfig = {}): Council {
  const {
    lensThreshold = 0.6,
    aggregateThreshold = 0.7,
  } = config

  // Resolve members
  const members: CouncilMemberConfig[] = config.members ?? ALL_LENSES.map(lens => ({
    lens,
    weight: 1,
  }))

  // L4: Event bus for score aggregation
  const bus: EventBus = eventBus({ persistent: true })

  // L4: Task engine for parallel evaluation
  const engine: TaskEngine = taskEngine()

  // Create an L5 agent for each council member.
  // The agent's tool receives code/spec/lang through the planner step input,
  // which is merged with the task engine's workflow input.
  function createMemberAgent(member: CouncilMemberConfig, code: string, spec: string, lang: string): Agent {
    const evalFn = member.evaluate ?? DEFAULT_EVALUATORS[member.lens]

    const evalTool: ToolConfig = {
      name: `evaluate-${member.lens}`,
      description: `Evaluate code through the ${member.lens} lens`,
      execute: () => {
        // code/spec/lang are captured in the closure from the evaluation call
        return evalFn(code, spec, lang)
      },
    }

    return agent({
      name: `council-${member.lens}`,
      tools: [evalTool],
      // One call per member: the agent's own retry would run a failing evaluator again.
      safety: { maxRetries: 0 },
      planner: {
        plan: () => [
          { name: 'eval', tool: `evaluate-${member.lens}`, input: {} },
        ],
      },
    })
  }

  function synthesizeFromScores(scores: LensScore[]): string {
    const failing = scores.filter(s => !s.pass)
    if (failing.length === 0) {
      return 'All evaluation criteria met.'
    }

    const feedbackLines = failing.map(s =>
      `[${s.lens}] (${(s.score * 100).toFixed(0)}%): ${s.feedback}`
    )
    return `Improvements needed:\n${feedbackLines.join('\n')}`
  }

  const councilInstance: Council = {
    async evaluate(code: string, spec: string, lang: string): Promise<EvaluationResult> {
      // Each member once, in parallel through the task engine. Until 29 Nov 2026 the engine's
      // results were not found and every member ran again, one by one (twice in all), and in that
      // second run a member that threw rejected the whole evaluation. The rules proved in Lean
      // (Level6.lean, `council_*`): a score is held between 0 and 1 (not a number: 0), a member that
      // fails scores 0, a weight of 0 counts for nothing, a score that reaches its threshold passes.
      // Until then scores were not held (1.7 raised the aggregate above 1), and the weights were
      // matched to the scores by position, wrong when a score was missing.
      const byLens = new Map<CouncilMemberConfig, LensScore>()
      const workflowName = `council-eval-${Date.now()}-${Math.random()}`
      const steps: StepDefinition[] = members.map((member, i) => ({
        name: `eval-${i}-${member.lens}`,
        fn: async () => {
          let lensResult: LensScore
          try {
            const result = await createMemberAgent(member, code, spec, lang).run(`evaluate ${member.lens}`)
            if (!result.ok) throw new Error(result.error ?? 'unknown')
            const raw = result.result as LensScore | number
            const value = typeof raw === 'number' ? raw : raw?.score
            lensResult = { lens: member.lens, score: held(value), feedback: typeof raw === 'object' && raw ? raw.feedback ?? '' : '', pass: false }
          } catch (e) {
            lensResult = { lens: member.lens, score: 0, feedback: `Evaluation failed: ${e instanceof Error ? e.message : String(e)}`, pass: false }
          }
          lensResult.pass = lensResult.score >= (member.threshold ?? lensThreshold) - EPS
          byLens.set(member, lensResult)
          bus.publish(`council:score:${member.lens}`, lensResult)
          return lensResult
        },
      }))
      engine.define(workflowName, steps)
      await engine.run(workflowName, { code, spec, lang })
      const scores: LensScore[] = members.map((m) => byLens.get(m)!)

      // Weighted aggregate; a weight below 0 counts as 0
      let totalWeight = 0
      let weightedSum = 0
      members.forEach((m, i) => {
        const weight = Math.max(0, m.weight ?? 1)
        weightedSum += scores[i]!.score * weight
        totalWeight += weight
      })
      const aggregate = totalWeight > 0 ? weightedSum / totalWeight : 0

      const feedback = synthesizeFromScores(scores)

      return {
        scores,
        aggregate,
        pass: config.requireUnanimous ? scores.every((s) => s.pass) : aggregate >= aggregateThreshold - EPS,
        feedback,
      }
    },

    synthesize(scores: LensScore[]): string {
      return synthesizeFromScores(scores)
    },
  }

  return councilInstance
}

export default { council }
