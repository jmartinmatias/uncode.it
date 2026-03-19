# SPEC: mirror

## Purpose
Self-modeling. Builds a model of its own decision-making process. Traces WHY each choice was made, not just what was chosen. Detects its own biases — systematic preferences and over-optimization patterns. Identifies blind spots — things the system doesn't know it doesn't know. Produces a "consciousness journal" where at each step, the system knows what it knows and what it doesn't.

## Composed From (Level 9)
- `philosopher` — deep questioning used to interrogate the system's own reasoning and assumptions

## Composed From (Level 8)
- `observer` — cross-ecosystem pattern detection turned inward to observe the system's own behavior
- `governor` — constraint enforcement used to detect when self-model diverges from actual behavior

## Interface (pseudocode)
```
createMirror(options) -> Mirror

Options:
  traceDepth: number                     (how many causal layers deep to trace a decision, default 5)
  biasThreshold: number                  (0-1, minimum pattern strength to flag as bias, default 0.3)
  blindSpotSensitivity: number           (0-1, how aggressively to search for unknowns, default 0.5)
  journalCapacity: number               (max journal entries before oldest are pruned, default 1000)
  reflectionWindow: number              (number of recent decisions to include in reflect(), default 50)

mirror.attach(system)                   -> void
mirror.detach(systemId)                 -> boolean
mirror.reflect()                        -> Promise<ReflectionResult>
mirror.biases()                         -> Bias[]
mirror.blindSpots()                     -> BlindSpot[]
mirror.journal()                        -> JournalEntry[]
mirror.on(event, handler)              -> unsubscribe
mirror.destroy()                        -> void

System:
  id: string
  name: string
  decide: function                       (the decision function to monitor)
  context: Record<string, any>           (current state visible to the system)

ReflectionResult:
  window: number                         (how many recent decisions were analyzed)
  traces: DecisionTrace[]               (causal chains for each decision)
  biasesDetected: Bias[]                (new biases found in this reflection)
  blindSpots: BlindSpot[]              (new blind spots identified)
  selfModelAccuracy: number             (0-1, how well the mirror's model predicted actual decisions)
  duration: number                       (ms)

DecisionTrace:
  decisionId: string
  timestamp: number
  choice: any                            (what was decided)
  alternatives: any[]                   (what else could have been decided)
  reason: string                         (first-order: why this choice)
  deeperReasons: string[]               (second-order and beyond: why that reason, recursively up to traceDepth)
  confidence: number                     (0-1, how confident the trace is in its causal chain)

Bias:
  id: string
  name: string                           (e.g. 'recency-preference', 'complexity-aversion', 'familiarity-bias')
  description: string
  evidence: string[]                    (decision ids that exhibit this bias)
  strength: number                       (0-1, how pronounced the pattern is)
  firstDetected: number                 (timestamp)
  occurrences: number                   (how many times observed)

BlindSpot:
  id: string
  description: string                    (what the system doesn't know it doesn't know)
  inferredFrom: string                  (how the blind spot was deduced — e.g. "no decisions ever consider X")
  severity: number                       (0-1, estimated impact of this ignorance)
  category: 'data' | 'perspective' | 'assumption' | 'capability'

JournalEntry:
  timestamp: number
  type: 'decision' | 'reflection' | 'bias' | 'blindspot' | 'insight'
  summary: string                        (human-readable description of what happened)
  knowsAbout: string[]                  (what the system is aware of at this point)
  uncertainAbout: string[]              (what the system knows it doesn't know)
  unaware: string[]                     (what the mirror suspects the system doesn't know it doesn't know)

Events:
  'decision:traced'                      (a decision was observed and its causal chain reconstructed)
  'bias:detected'                        (a new bias pattern was identified)
  'blindspot:found'                     (a new blind spot was inferred)
  'reflection:complete'                 (a reflect() call finished)
```

## Behavior
- attach() registers a system for monitoring; throws if system is null/undefined or missing id/name/decide
- attach() wraps the system's decide function to intercept and trace every decision
- attach() with a system whose id already exists throws; use detach() first to re-attach
- detach() removes monitoring from a system by id; returns true if it existed, false otherwise
- detach() restores the original decide function on the system
- detach() throws if the system is mid-decision (a traced decision is in progress)
- reflect() analyzes the most recent `reflectionWindow` decisions across all attached systems
- reflect() builds causal chains up to `traceDepth` layers deep for each decision by recursively asking "why" of each reason
- reflect() compares the mirror's predictive model of what the system would decide against what it actually decided; the ratio is selfModelAccuracy
- reflect() with no decisions recorded returns a ReflectionResult with empty traces, no biases, no blind spots, and selfModelAccuracy of 0
- biases() returns all biases detected across all reflections, sorted by strength descending
- A bias is detected when 3+ decisions in the reflection window exhibit the same systematic preference
- Biases below biasThreshold strength are not reported
- blindSpots() returns all blind spots inferred across all reflections, sorted by severity descending
- Blind spots are inferred by analyzing what categories of information are never considered in decisions — absences rather than presences
- journal() returns all journal entries in chronological order, oldest first
- A JournalEntry is created automatically for each traced decision, each reflection, each bias detection, and each blind spot discovery
- When journal exceeds journalCapacity, the oldest entries are pruned, but entries of type 'bias' and 'blindspot' are preserved longer (pruned last)
- destroy() detaches all systems, clears the journal, biases, and blind spots, and removes all event listeners
- destroy() on an already-destroyed mirror throws
- Events are emitted synchronously within the operation that triggers them
- on() returns an unsubscribe function; calling it prevents future handler invocations
- 'decision:traced' fires each time an attached system makes a decision, with the DecisionTrace
- 'bias:detected' fires when a new bias is identified during reflect(), not when existing biases are strengthened
- 'blindspot:found' fires when a new blind spot is inferred during reflect()
- 'reflection:complete' fires after reflect() finishes, with the full ReflectionResult
