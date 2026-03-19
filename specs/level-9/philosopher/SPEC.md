# SPEC: philosopher

## Purpose
Foundation questioning. Questions the axioms and structure of the system itself. Runs "what-if" simulations to model the impact of structural changes. Proposes restructurings backed by evidence and impact analysis. Enables the system to reason about its own design and evolve deliberately rather than accidentally.

## Composed From (Level 8)
- `governor` — governance rules and policies that constrain structural changes
- `observer` — cross-ecosystem pattern data used as evidence for questioning and proposals

## Composed From (Level 7)
- `genesis` — primitive generation capabilities used to model hypothetical new primitives during simulation

## Composed From (Level 6)
- `evolver` — strategy optimization applied to restructuring proposals

## Interface (pseudocode)
```
createPhilosopher(options) -> Philosopher

Options:
  maxSimulationDepth: number           (maximum cascade depth for what-if simulations, default 5)
  questionBreadth: number              (how many questions to generate per aspect, default 10)
  impactThreshold: number              (0-1, minimum impact score for a proposal to be retained, default 0.3)
  evidenceRequired: number             (minimum evidence items to support a proposal, default 5)

philosopher.loadSystem(systemDescription) -> void
philosopher.question(aspect)              -> Promise<Question[]>
philosopher.simulate(hypothesis)          -> Promise<SimulationResult>
philosopher.propose(restructuring)        -> Promise<Proposal>
philosopher.questions()                   -> Question[]
philosopher.simulations()                 -> SimulationResult[]
philosopher.proposals()                   -> Proposal[]
philosopher.on(event, handler)            -> unsubscribe
philosopher.destroy()                     -> void

SystemDescription:
  levels: Level[]
  primitives: PrimitiveRef[]           (all primitives across all levels)
  dependencies: Dependency[]           (cross-level dependency graph)
  rules: string[]                      (governance rules / axioms)
  dimensions: string[]                 (e.g. 'composition', 'state', 'flow')

Level:
  number: number
  name: string
  primitiveIds: string[]

PrimitiveRef:
  id: string
  name: string
  level: number
  dependsOn: string[]                  (ids of primitives this one composes from)
  usedBy: string[]                     (ids of primitives that compose this one)

Dependency:
  from: string                         (primitive id)
  to: string                           (primitive id)
  type: 'composes' | 'extends' | 'uses'

Question:
  id: string
  aspect: string                       (what was questioned, e.g. "levels", "hierarchy")
  text: string                         (the question itself)
  type: 'foundational' | 'structural' | 'redundancy' | 'missing' | 'boundary'
  depth: 'surface' | 'deep' | 'existential'
  relatedPrimitives: string[]          (primitive ids relevant to this question)
  createdAt: number

Hypothesis:
  id: string
  description: string                  (what structural change to simulate)
  action: 'remove' | 'merge' | 'split' | 'move' | 'add' | 'restructure'
  targets: string[]                    (primitive or level ids affected)
  parameters: Record<string, any>      (action-specific parameters)

SimulationResult:
  hypothesis: Hypothesis
  impact: Impact
  sideEffects: SideEffect[]
  viability: number                    (0-1, overall viability of this change)
  duration: number                     (ms)

Impact:
  directlyAffected: string[]           (primitive ids directly changed)
  cascadeAffected: string[]            (primitive ids affected by cascade)
  brokenDependencies: Dependency[]
  orphanedPrimitives: string[]         (primitives left with no dependents or dependencies)
  score: number                        (0-1, magnitude of impact)

SideEffect:
  description: string
  severity: 'beneficial' | 'neutral' | 'harmful'
  probability: number                  (0-1)
  affectedPrimitives: string[]

Restructuring:
  id: string
  title: string
  description: string
  changes: Change[]
  motivation: string                   (why this restructuring is proposed)

Change:
  action: 'remove' | 'merge' | 'split' | 'move' | 'add'
  targets: string[]
  details: string

Proposal:
  restructuring: Restructuring
  simulations: SimulationResult[]      (supporting simulation evidence)
  evidence: Evidence[]                 (observed data supporting the change)
  impactSummary: Impact
  recommendation: 'proceed' | 'defer' | 'reject'
  reasoning: string
  createdAt: number

Evidence:
  source: string
  type: 'pattern' | 'anomaly' | 'trend' | 'redundancy' | 'gap'
  description: string
  strength: number                     (0-1)

Events:
  'question:raised'                    (new question generated)
  'simulation:started'                 (what-if simulation begun)
  'simulation:complete'                (simulation finished)
  'proposal:created'                   (new restructuring proposal)
  'insight:discovered'                 (emergent insight found during questioning or simulation)
```

## Behavior
- loadSystem() registers the current system description for analysis; throws if systemDescription is null or missing levels
- loadSystem() can be called multiple times; each call replaces the previous system description
- loadSystem() builds an internal dependency graph and identifies critical primitives (those with high fan-out)
- question() generates questions about the given aspect (e.g. "levels", "dimensions", "hierarchy", "axioms")
- question() throws if no system has been loaded
- question() generates up to questionBreadth questions, spanning types: foundational ("why does this exist?"), structural ("could this be organized differently?"), redundancy ("do these overlap?"), missing ("what's absent?"), boundary ("should this boundary be here?")
- Questions are generated by analyzing the dependency graph for the given aspect: high-fan-out nodes raise structural questions, leaf nodes raise foundational questions, clusters raise boundary questions
- simulate() takes a hypothesis and models its impact on the loaded system without making actual changes
- simulate() throws if no system is loaded or if hypothesis targets reference non-existent primitives/levels
- simulate() for 'remove' action traces all dependents of the target up to maxSimulationDepth and reports broken dependencies
- simulate() for 'merge' action computes the union of dependents/dependencies of the targets and reports conflicts
- simulate() for 'split' action models how dependents would be redistributed across the new primitives
- simulate() for 'move' action models cross-level dependency changes and reports any level-order violations
- simulate() for 'add' action models where the new primitive fits in the dependency graph and what it could simplify
- Viability score is computed as: 1 - (brokenDependencies.length / totalDependencies) * (harmfulSideEffects / totalSideEffects)
- propose() takes a restructuring and generates a formal proposal with impact analysis
- propose() runs simulate() for each change in the restructuring and aggregates results
- propose() requires at least evidenceRequired evidence items from the observer; throws if insufficient evidence
- propose() recommendation is 'proceed' if aggregate viability > 0.7 and impactScore < impactThreshold, 'defer' if viability > 0.4, 'reject' otherwise
- proposals() returns all proposals sorted by recommendation ('proceed' first), then by createdAt descending
- questions() returns all questions generated across all question() calls, sorted by depth ('existential' first), then by createdAt descending
- simulations() returns all completed simulations sorted by viability descending
- destroy() clears all state (system, questions, simulations, proposals) and removes all event listeners
- destroy() on an already-destroyed philosopher throws
- on() returns an unsubscribe function; calling it prevents future handler invocations
- Events are emitted synchronously within the operation that triggers them
