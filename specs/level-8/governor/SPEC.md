# SPEC: governor

## Purpose
Meta-governance and rule evolution. Evolves the council evaluation criteria themselves based on observed outcomes, manages conflicts between ecosystems, and controls systemic quality by detecting cascade breakage from lower-level changes.

## Composed From (Level 7)
- `federation` — access to all federated factories and cross-factory coordination

## Composed From (Level 6)
- `evolver` — strategy optimization applied to governance rules
- `council` — the evaluation system whose rules are being governed

## Composed From (Level 5)
- `agent` — intelligence for conflict resolution, rule synthesis, and audit analysis

## Interface (pseudocode)
```
createGovernor(options) -> Governor

Options:
  federation: Federation                 (L7 federation to govern)
  ruleEvolutionThreshold: number         (minimum evidence count to trigger rule evolution, default 10)
  cascadeDepth: number                   (how many levels deep to check for cascade effects, default 3)
  auditInterval: number                  (ms between automatic audits, default 0 / manual only)

governor.govern(federation?)             -> void
governor.evolveRules(council, evidence)  -> Promise<RuleEvolution>
governor.resolve(conflict)               -> Promise<Resolution>
governor.audit(level?, language?)         -> Promise<AuditReport>
governor.policies()                      -> Policy[]
governor.on(event, handler)              -> unsubscribe
governor.stop()                          -> void

RuleEvolution:
  council: string                        (council identifier)
  previousRules: Rule[]
  proposedRules: Rule[]
  evidence: RuleEvidence[]
  applied: boolean
  reason: string

Rule:
  id: string
  name: string
  description: string
  weight: number                         (0-1, importance in evaluation)
  threshold: number                      (minimum score to pass)

RuleEvidence:
  type: 'false-positive' | 'false-negative' | 'score-drift' | 'outcome-mismatch'
  description: string
  occurrences: number
  samples: string[]                      (example primitive ids)

Conflict:
  id: string
  type: 'resource' | 'naming' | 'dependency' | 'versioning'
  parties: string[]                      (ecosystem/factory names)
  description: string
  priority: 'low' | 'medium' | 'high' | 'critical'

Resolution:
  conflict: Conflict
  strategy: 'merge' | 'partition' | 'priority' | 'deprecate'
  description: string
  actions: string[]                      (steps taken to resolve)
  resolved: boolean

AuditReport:
  level: number | 'all'
  language: string | 'all'
  timestamp: number
  findings: AuditFinding[]
  cascades: CascadeRisk[]
  overallHealth: 'healthy' | 'degraded' | 'critical'

AuditFinding:
  level: number
  primitive: string
  issue: string
  severity: 'info' | 'warning' | 'critical'

CascadeRisk:
  source: { level: number, primitive: string }
  affected: { level: number, primitive: string }[]
  probability: number                    (0-1)
  impact: 'low' | 'medium' | 'high'

Policy:
  id: string
  name: string
  description: string
  scope: 'global' | 'level' | 'ecosystem'
  active: boolean
  createdAt: number
  updatedAt: number

Events:
  'rule:evolved'                         (council rules updated)
  'rule:rejected'                        (proposed rule evolution rejected)
  'conflict:detected'                    (new conflict identified)
  'conflict:resolved'                    (conflict resolution complete)
  'audit:started'                        (audit in progress)
  'audit:complete'                       (audit finished)
  'cascade:detected'                     (cascade breakage risk identified)
  'policy:created'                       (new governance policy)
  'policy:updated'                       (existing policy modified)
```

## Behavior
- govern() starts governing the provided federation (or the one from options); throws if no federation available
- govern() on an already-governing governor is idempotent (no error, no restart)
- If auditInterval > 0, automatic periodic audits are scheduled after govern() is called
- evolveRules() analyzes the provided evidence for patterns suggesting rule inadequacy
- Evidence types: false-positive (good code rejected), false-negative (bad code accepted), score-drift (scores trending without code quality change), outcome-mismatch (council verdict contradicts real-world outcome)
- evolveRules() requires at least ruleEvolutionThreshold evidence items to proceed; throws otherwise
- Proposed rule changes are conservative: weight adjustments capped at +/- 0.2, threshold adjustments capped at +/- 0.1 per evolution
- evolveRules() returns applied: true if the council accepted the new rules, false if the council's own validation rejected them
- resolve() takes a Conflict and determines a resolution strategy based on conflict type and priority
- Resource conflicts default to 'priority' strategy; naming conflicts default to 'merge'; dependency conflicts default to 'partition'; versioning conflicts default to 'deprecate'
- resolve() throws if conflict has no parties or empty description
- resolve() emits conflict:resolved with the resolution details
- audit() scans primitives at the specified level (or all levels) and language (or all languages)
- audit() builds a dependency graph and traces how changes at lower levels cascade upward to cascadeDepth
- CascadeRisk is reported when a primitive change has > 0.3 probability of breaking a dependent primitive
- overallHealth is 'critical' if any finding has severity 'critical', 'degraded' if any has 'warning', 'healthy' otherwise
- audit() with no arguments audits everything (level: 'all', language: 'all')
- policies() returns all governance policies sorted by scope (global first), then by updatedAt descending
- Policies are created automatically when rules evolve or conflicts are resolved, codifying the decision as reusable governance
- stop() halts governing and cancels any scheduled audits; accumulated policies persist
- stop() on a stopped governor is a no-op
- on() returns an unsubscribe function

## Rules proved (29 Nov 2026): the cascade
Proved in Lean (`governor_*` in `proofs/lean/Uncode/Level8.lean`) on a model of the graph: each
primitive with what it composes from. A change to a primitive can break those that compose from it,
then those that compose from them, and so on. The rest of the governor (rule evolution, conflicts,
audits, policies) is not modelled: the three implementations follow designs of their own there,
none of them the spec's. The code is tested against these rules.
- **What a change reaches in at most k steps is exactly what a path of at most k steps reaches.**
- **A primitive is in the cascade exactly when it is not the changed one and a path of at most `cascadeDepth` steps reaches it;** its distance is the fewest steps.
- **The changed primitive is never in its own cascade,** even when the graph loops back to it.
- **A deeper look never loses what a shallower one found,** at the same distance.

Choices made (29 Nov 2026): the affected primitives come by distance, then by name (as text); a
name is one primitive however many ecosystems have it; a cascade from a primitive that is not there
is an error. How likely a change is to break a dependent (the spec's 0.3) is not defined by the
spec, and is not modelled.

### The code against the definition itself (29 Nov 2026)
`scripts/governor_diff.py` runs the definition, through Lean's interpreter (`proofs/lean/diff/GovernorDiff.lean`),
beside the cascade in Python, TypeScript and Go, on random graphs (loops, diamonds, primitives that
compose from themselves, dependencies on names that are not primitives, depths from 0 to 5). Every
cascade, with its distances, must agree. In the test suite: 800 cases, all three agree, and on two
more seeds. The old TypeScript agreed on 101 cases of 800; the old Go had no cascade. All 12 planted
faults were caught on 300 cases.

### Fixed (29 Nov 2026, each shown by a test that fails on the old code)
- **Python: the depth was 10, not 3, and there were no distances.**
- **TypeScript: no depth at all, the changed primitive counted when a loop came back to it, and a primitive in two ecosystems counted twice.**
- **Go: no cascade check.**
