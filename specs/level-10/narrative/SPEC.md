# SPEC: narrative

## Purpose
Temporal coherence and meaning. Maintains a coherent story of the system across time. Every decision, event, and change fits into a narrative arc — origin, trajectory, destination. Detects mission drift when the system's behavior diverges from its stated purpose. Generates "meaning reports" that answer: is what we're building still valuable? For whom? Organizes the system's history into chapters representing distinct phases of its life.

## Composed From (Level 9)
- `philosopher` — deep questioning used to interrogate purpose, value, and coherence of the system's trajectory
- `synthesizer` — cross-domain creation used to weave disparate events into a unified narrative

## Composed From (Level 8)
- `governor` — constraint enforcement used to detect deviations from the system's stated mission

## Interface (pseudocode)
```
createNarrative(options) -> Narrative

Options:
  driftThreshold: number                 (0-1, how much deviation before flagging drift, default 0.3)
  chapterMinEvents: number              (minimum events before a chapter can close, default 10)
  meaningDepth: number                   (how many layers of "why does this matter" to explore, default 3)
  arcSensitivity: number                 (0-1, how quickly trajectory shifts are detected, default 0.5)

narrative.chronicle(event)              -> void
narrative.arc()                         -> NarrativeArc
narrative.drift()                       -> Promise<DriftAnalysis>
narrative.meaning(scope)               -> Promise<MeaningReport>
narrative.chapters()                    -> Chapter[]
narrative.on(event, handler)           -> unsubscribe
narrative.destroy()                     -> void

SystemEvent:
  id: string
  timestamp: number
  type: 'decision' | 'change' | 'milestone' | 'failure' | 'recovery' | 'discovery'
  description: string                    (what happened)
  significance: number                   (0-1, how important this event is to the overall narrative)
  actors: string[]                      (system components or users involved)
  context: Record<string, any>

NarrativeArc:
  origin: ArcPoint                       (where the system started — its founding purpose and initial state)
  trajectory: ArcPoint                  (where the system is currently heading based on recent events)
  destination: ArcPoint                 (where the system claims to be going — its stated mission)
  coherence: number                      (0-1, how well trajectory aligns with the line from origin to destination)
  momentum: number                       (0-1, how rapidly the system is progressing along its arc)
  tension: string[]                     (unresolved conflicts or contradictions in the narrative)

ArcPoint:
  description: string
  timestamp: number | null              (null for destination if it hasn't been reached)
  themes: string[]                      (dominant themes at this point)

DriftAnalysis:
  drifting: boolean                      (true if deviation exceeds driftThreshold)
  deviation: number                      (0-1, how far the system has drifted from its mission)
  direction: string                      (toward what the system is drifting)
  causes: DriftCause[]                  (what events or patterns caused the drift)
  recommendation: string                (suggested correction or acknowledgment)

DriftCause:
  description: string
  events: string[]                      (event ids that contributed)
  weight: number                         (0-1, how much this cause contributes to the overall drift)

MeaningReport:
  scope: string                          (what was analyzed — 'full', a chapter id, or a time range)
  valuable: boolean                      (overall assessment: is this still valuable?)
  forWhom: Stakeholder[]               (who benefits and how)
  whyItMatters: string[]               (layers of meaning, from surface to deep, up to meaningDepth)
  whyItMightNot: string[]             (honest counterarguments)
  coherenceWithMission: number          (0-1, how aligned current work is with stated purpose)
  existentialRisks: string[]           (threats to the system's continued relevance)

Stakeholder:
  name: string
  relationship: string                   (how they relate to the system)
  benefitLevel: number                  (0-1, how much they benefit)
  trend: 'increasing' | 'stable' | 'decreasing'

Chapter:
  id: string
  title: string                          (generated title summarizing this phase)
  startTimestamp: number
  endTimestamp: number | null           (null if chapter is still open)
  events: string[]                      (event ids belonging to this chapter)
  themes: string[]                      (dominant themes of this chapter)
  summary: string                        (narrative summary of what happened in this chapter)
  open: boolean                          (true if this is the current chapter)

Events:
  'chapter:opened'                       (a new chapter has begun)
  'chapter:closed'                      (a chapter has ended and a new one opened)
  'drift:detected'                      (mission drift exceeds driftThreshold)
  'meaning:assessed'                    (a meaning report was generated)
```

## Behavior
- chronicle() records a system event into the narrative; throws if event is null/undefined or missing id/description
- chronicle() assigns the event to the current open chapter
- chronicle() automatically opens a new chapter if no chapter exists yet, emitting 'chapter:opened'
- chronicle() detects thematic shifts: if the event's themes diverge significantly from the current chapter's themes, the current chapter is closed and a new one opened
- A chapter is only closed via thematic shift if it contains at least chapterMinEvents events
- chronicle() updates the NarrativeArc trajectory based on the new event, weighted by the event's significance
- chronicle() with a duplicate event id throws
- arc() returns the current NarrativeArc; throws if no events have been chronicled
- arc() coherence is calculated as the cosine similarity between the trajectory vector and the origin-to-destination vector
- arc() momentum is calculated from the rate of significant events (significance >= 0.5) over recent time
- arc() tension lists contradictions detected between events — e.g. a stated goal of simplicity alongside increasing complexity
- drift() analyzes the full event history and returns a DriftAnalysis
- drift() throws if no events have been chronicled
- drift() sets drifting to true only if deviation exceeds driftThreshold
- drift() emits 'drift:detected' if drifting is true
- drift() identifies causes by clustering events that pulled the trajectory away from the origin-destination line
- meaning() generates a MeaningReport for the given scope
- meaning() accepts scope values: 'full' (entire history), a chapter id, or an object { from: timestamp, to: timestamp }
- meaning() throws if scope references a chapter id that doesn't exist or if no events have been chronicled
- meaning() whyItMatters contains meaningDepth entries, each going one layer deeper than the previous
- meaning() whyItMightNot provides genuine counterarguments, not straw men
- meaning() emits 'meaning:assessed' with the full report
- chapters() returns all chapters in chronological order, oldest first
- chapters() returns an empty array if no events have been chronicled
- The first chapter is automatically opened when the first event is chronicled
- Each chapter receives a generated title summarizing its events after it is closed
- Open chapters have a provisional title that updates as events are added
- destroy() clears all events, chapters, the arc, and removes all event listeners
- destroy() on an already-destroyed narrative throws
- Events are emitted synchronously within the operation that triggers them
- on() returns an unsubscribe function; calling it prevents future handler invocations
