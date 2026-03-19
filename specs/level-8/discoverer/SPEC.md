# SPEC: discoverer

## Purpose
Autonomous discovery of new primitives. Analyzes gaps in the primitive hierarchy by detecting frequent compositions that lack a dedicated primitive, generates SPEC.md proposals for new primitives from observed patterns, and submits them to a council for validation.

## Composed From (Level 7)
- `genesis` — factory-of-factories used to understand domain decomposition and gaps
- `registry` — access to all known primitives and their metadata

## Composed From (Level 6)
- `factory` — build infrastructure for testing proposed primitives
- `council` — evaluation of generated proposals

## Composed From (Level 5)
- `agent` — intelligence for gap analysis, pattern recognition, and spec generation

## Interface (pseudocode)
```
createDiscoverer(options) -> Discoverer

Options:
  registry: Registry                     (L7 registry of known primitives)
  compositionThreshold: number           (minimum composition frequency to flag a gap, default 5)
  confidenceThreshold: number            (minimum confidence score 0-1 for proposal generation, default 0.7)
  maxProposals: number                   (maximum active proposals, default 50)

discoverer.analyze(registry?)            -> AnalysisResult
discoverer.gaps()                        -> Gap[]
discoverer.propose(gap)                  -> Proposal
discoverer.proposals()                   -> Proposal[]
discoverer.submit(proposal, council)     -> Promise<SubmissionResult>
discoverer.on(event, handler)            -> unsubscribe
discoverer.destroy()                     -> void

AnalysisResult:
  scannedPrimitives: number
  scannedCompositions: number
  gapsFound: number
  timestamp: number

Gap:
  id: string                             (unique identifier)
  description: string                    (what the missing primitive would do)
  evidence: GapEvidence[]
  confidence: number                     (0-1, how strong the evidence is)
  suggestedLevel: number                 (which level the new primitive belongs to)
  suggestedName: string                  (proposed primitive name)
  detectedAt: number

GapEvidence:
  type: 'composition-frequency' | 'usage-pattern' | 'cross-ecosystem-demand'
  primitives: string[]                   (primitives involved)
  frequency: number                      (how often observed)
  source: string                         (ecosystem or factory)

Proposal:
  id: string
  gap: Gap
  specContent: string                    (generated SPEC.md content)
  scenariosContent: string               (generated SCENARIOS.md content)
  status: 'draft' | 'submitted' | 'accepted' | 'rejected'
  councilFeedback?: string
  councilScore?: number
  createdAt: number
  updatedAt: number

SubmissionResult:
  accepted: boolean
  score: number
  feedback: string
  proposal: Proposal                     (updated with council result)

Events:
  'gap:detected'                         (new gap identified)
  'gap:updated'                          (existing gap evidence strengthened)
  'proposal:created'                     (new SPEC proposal generated)
  'proposal:submitted'                   (proposal sent to council)
  'proposal:accepted'                    (council accepted the proposal)
  'proposal:rejected'                    (council rejected the proposal)
  'analysis:complete'                    (full analysis cycle finished)
```

## Behavior
- analyze() scans the provided registry (or the default one from options) for all primitives and their composition relationships
- analyze() identifies compositions that occur at or above compositionThreshold but have no dedicated primitive
- Each identified composition cluster becomes a Gap with a confidence score based on frequency, cross-ecosystem presence, and consistency
- analyze() throws if no registry is available (neither passed as argument nor in options)
- Gaps with confidence below confidenceThreshold are still stored but marked low-confidence
- gaps() returns all detected gaps sorted by confidence descending
- Gap ids are deterministic: derived from the sorted primitives involved (same composition always produces the same gap id)
- If analyze() is called again, existing gaps are updated (evidence merged, confidence recalculated) rather than duplicated
- propose(gap) generates a SPEC.md and SCENARIOS.md for the proposed primitive
- propose() throws if the gap has confidence below confidenceThreshold
- propose() throws if maxProposals limit is reached
- The generated spec follows the project's spec format: Purpose, Composed From, Interface, Behavior sections
- The generated scenarios include 10-15 holdout test scenarios derived from the gap's evidence
- propose() sets proposal status to 'draft'
- proposals() returns all proposals sorted by status (draft first, then submitted, accepted, rejected), then by createdAt descending
- submit(proposal, council) sends the proposal's specContent to the council for evaluation
- submit() throws if proposal status is not 'draft' (cannot resubmit)
- If council score >= 0.7, proposal status becomes 'accepted'; otherwise 'rejected'
- Council feedback and score are stored on the proposal
- submit() emits proposal:accepted or proposal:rejected based on outcome
- destroy() clears all gaps, proposals, and event handlers
