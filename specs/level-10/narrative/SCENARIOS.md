# SCENARIOS: narrative
# HOLDOUT

## S1: Chronicle a first event opens a chapter
- const n = createNarrative({}); n.chronicle({ id: "e1", timestamp: 1000, type: "milestone", description: "System initialized", significance: 0.9, actors: ["core"], context: {} }); n.chapters().length === 1; n.chapters()[0].open === true

## S2: Chronicle null event throws
- const n = createNarrative({}); n.chronicle(null) throws error about null/undefined event

## S3: Chronicle event missing description throws
- n.chronicle({ id: "e1", timestamp: 1000, type: "decision" }) throws error about missing description

## S4: Chronicle duplicate event id throws
- n.chronicle(event1 with id "e1"); n.chronicle(event2 with id "e1") throws error about duplicate id

## S5: Events are assigned to the current open chapter
- n.chronicle(event1); n.chronicle(event2); n.chapters()[0].events.length === 2

## S6: Thematic shift closes chapter and opens new one
- createNarrative({ chapterMinEvents: 2 }); chronicle 3 events about "database optimization"; chronicle 1 event about "user interface redesign" with sharply different themes. n.chapters().length === 2; n.chapters()[0].open === false; n.chapters()[1].open === true

## S7: Chapter not closed if below chapterMinEvents
- createNarrative({ chapterMinEvents: 10 }); chronicle 3 events; chronicle 1 event with different themes. n.chapters().length === 1 (too few events to trigger chapter close)

## S8: Arc returns current narrative state
- Chronicle 5 events. const a = n.arc(); a.origin !== undefined; a.trajectory !== undefined; a.destination !== undefined; a.coherence >= 0 && a.coherence <= 1

## S9: Arc throws with no events
- const n = createNarrative({}); n.arc() throws error about no events

## S10: Arc coherence reflects alignment
- Chronicle 10 events all consistent with the stated mission. n.arc().coherence >= 0.7

## S11: Arc tension detects contradictions
- Chronicle events: "committed to simplicity" followed by "added 5 new abstraction layers". n.arc().tension.length >= 1

## S12: Drift analysis detects mission drift
- Chronicle 10 events where the last 5 progressively diverge from the initial mission theme. const d = await n.drift(); d.drifting === true; d.deviation > 0.3

## S13: Drift analysis with no drift
- Chronicle 10 events all aligned with mission. const d = await n.drift(); d.drifting === false; d.deviation < 0.3

## S14: Drift throws with no events
- await n.drift() throws error about no events

## S15: Drift identifies causes
- Chronicle events causing drift. const d = await n.drift(); d.causes.length >= 1; d.causes[0].events.length >= 1

## S16: Meaning report for full scope
- Chronicle 15 events. const r = await n.meaning("full"); r.scope === "full"; r.forWhom.length >= 1; r.whyItMatters.length >= 1

## S17: Meaning report respects meaningDepth
- createNarrative({ meaningDepth: 4 }); chronicle 10 events. const r = await n.meaning("full"); r.whyItMatters.length === 4

## S18: Meaning report for specific chapter
- Chronicle enough events to have 2 chapters. const ch = n.chapters()[0]; const r = await n.meaning(ch.id); r.scope === ch.id

## S19: Meaning report for non-existent chapter throws
- await n.meaning("nonexistent-chapter") throws error about chapter not found

## S20: Meaning whyItMightNot provides genuine counterarguments
- Chronicle 10 events about a successful product. const r = await n.meaning("full"); r.whyItMightNot.length >= 1; each entry is a substantive concern, not empty

## S21: Chapters are chronological
- Chronicle events spanning 3 chapter transitions. const chs = n.chapters(); chs[0].startTimestamp < chs[1].startTimestamp; chs[1].startTimestamp < chs[2].startTimestamp

## S22: Closed chapter has a generated title
- Chronicle enough events to close a chapter. const ch = n.chapters()[0]; ch.open === false; ch.title is a non-empty string; ch.summary is a non-empty string

## S23: chapter:opened event fires
- let fired = false; n.on("chapter:opened", () => { fired = true; }); n.chronicle(firstEvent); fired === true

## S24: drift:detected event fires when drifting
- let fired = false; n.on("drift:detected", () => { fired = true; }); chronicle drift-causing events; await n.drift(); fired === true

## S25: Unsubscribe prevents handler invocation
- const unsub = n.on("chapter:opened", handler); unsub(); n.chronicle(firstEvent); handler NOT called

## S26: Destroy clears all state
- n.chronicle(event1); n.destroy(); n.chapters() throws (destroyed)

## S27: Destroy on destroyed narrative throws
- n.destroy(); n.destroy() throws error
