# 088 · narrative

Level 10 (Self and others) · family: Reflection · introduced 2026-03-19

## What it is

Keeps the story of a system across time. The events of the system are chronicled, each with its time. The narrative puts them in chapters, a chapter ending where the story turns to something else. An arc says where a part of the system started, where it is heading now and where it means to go; the narrative names the arcs whose heading has left that mission (drift), with where they are heading instead and since which events. A report says how much of a period fits an arc, which events fit none, and whether the period was of value.

## Interface

```
createNarrative(config) -> Narrative

Config:
  chapterMinEvents: number         (a shift ends a chapter only when the chapter has at least this many events, default 10)
  driftThreshold: number           (an arc drifts when its deviation is above this, 0 to 1, default 0.3)

narrative.chronicle(event)                        -> void
narrative.events()                                -> ChronicleEvent[]
narrative.chapters()                              -> Chapter[]
narrative.formChapters()                          -> Chapter[]
narrative.trackArc(name, origin, destination)     -> Arc
narrative.advanceArc(arcId, eventId, trajectory)  -> Arc
narrative.completeArc(arcId)                      -> Arc
narrative.abandonArc(arcId)                       -> Arc
narrative.arcs()                                  -> Arc[]
narrative.detectDrift()                           -> Drift[]
narrative.generateReport(title, start, end)       -> Report
narrative.status()                                -> Status
narrative.on(event, handler)                      -> unsubscribe
narrative.destroy()                               -> void

ChronicleEvent: kind: 'milestone' | 'incident' | 'shift' | 'discovery', id, timestamp, title, description?,
                and by kind: significance? | severity?, resolved? | from?, to? | impact?
Chapter:        id, title, startTime, endTime, events: ChronicleEvent[], summary, theme, open
Arc:            id, name, origin, trajectory, destination, events: string[], steps: ArcStep[],
                status: 'active' | 'completed' | 'abandoned', coherence
ArcStep:        eventId, trajectory
Drift:          arcId, description, deviation, severity: 'low' | 'medium' | 'high', direction: string[], causes: string[]
Report:         id, timestamp, title, period: {start, end}, eventsReviewed, chaptersReviewed, arcsTracked,
                driftsDetected, value: 'high' | 'moderate' | 'low' | 'unknown', valueAssessment,
                coherenceScore, unaligned: string[], insights: string[]
Status:         eventsChronicled, chaptersFormed, arcsTracked, arcsDrifting, reportsGenerated

Events:         'event:chronicled' {event}, 'chapter:formed' {chapter}, 'arc:updated' {arc},
                'drift:detected' {drift}, 'report:generated' {report}
```

Names follow each language: `form_chapters`, `track_arc`, `advance_arc`, `detect_drift`, `generate_report`, `chapter_min_events`, `drift_threshold` in Python, where an event is a `ChronicleEvent` that cannot be changed, with `source` and `target` for `from` and `to` (`from` is a word of the language), a report has `start` and `end` in place of `period`, and the factory is `narrative(config)`; `FormChapters`, `TrackArc`, `WithChapterMinEvents`, `WithDriftThreshold` in Go. In Go the calls that can refuse return an error where the others throw, a report has `Start` and `End`, and what a listener gets is one struct whose field of that kind is set.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

58 theorems in `proofs/lean/Uncode/Level10.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `narrative_chapters_keep_every_event`: The chapters, one after the other, are the events in the order of their time: no event is left out and none is added.
- `narrative_chapters_hold_the_events`: Every event chronicled is in the chapters as often as it was given: the chapters, read in order, are the events rearranged.
- `narrative_chapters_in_time_order`: Read from the first chapter to the last, no event comes before an earlier one.
- `narrative_no_empty_chapter`: No chapter is empty.
- `narrative_later_chapter_starts_with_shift`: Every chapter after the first starts with a shift.
- `narrative_closed_chapter_long_enough`: Every chapter but the last has at least `min` events.
- `narrative_shift_inside_came_early`: A shift that is inside a chapter, not at its start, came when the chapter had fewer than `min` events.
- `narrative_no_shift_one_chapter`: With no shift among the events, there is one chapter and it holds them all.
- `narrative_no_event_no_chapter`: With no event there is no chapter.
- `narrative_stray_exact`: A word is stray exactly when it is a word of the heading and not a word of the mission.
- `narrative_stray_once`: No stray word is listed twice.
- `narrative_deviation_bounded`: A deviation is from 0 to 1: the stray words are never more than the words.
- `narrative_no_deviation_exact`: The deviation is 0 exactly when every word of the heading is a word of the mission.
- `narrative_on_mission_never_drifts`: An arc whose heading has only words of its mission does not drift, whatever the threshold.
- `narrative_new_arc_does_not_drift`: An arc with no event on it does not drift: it is heading where it started.
- `narrative_drift_exact`: The drifts are exactly the active arcs whose deviation is above the threshold.
- `narrative_closed_arc_never_drifts`: An arc that is completed or abandoned is never among the drifts.
- `narrative_threshold_one_no_drift`: With a threshold of 1 or more, nothing drifts.
- `narrative_lower_threshold_keeps_drifts`: Under a lower threshold every drift is still a drift.
- `narrative_causes_are_on_the_arc`: Every cause is an event of the arc.
- `narrative_causes_are_all_off`: Every step among the causes is off the mission.
- `narrative_causes_are_the_whole_run`: The causes are the end of the steps of the arc, and the step just before them, when there is one, is on the mission: the run is whole.
- `narrative_drift_has_a_cause`: An arc that drifts has a cause: its last event is one.
- `narrative_severity_exact`: A severity is 0, 1 or 2, and it is 2 exactly when the deviation is above 4/5.
- `narrative_event_ids_unique`: After any calls, no two events chronicled have the same id.
- `narrative_arc_ids_unique`: After any calls, no two arcs have the same id.
- `narrative_arc_holds_event_once`: After any calls, no event is on one arc twice.
- `narrative_arc_events_were_chronicled`: After any calls, every event on an arc was chronicled.
- `narrative_events_stay`: No call takes an event away or changes the order: what was chronicled stays as the start of what is chronicled.
- `narrative_closed_arc_stays`: An arc that is completed or abandoned is changed by no call.
- `narrative_unknown_event_changes_nothing`: A call that puts on an arc an event that was not chronicled changes nothing.
- `narrative_period_exact`: The events of a period are exactly the events chronicled whose time is in it.
- `narrative_aligned_exact`: An event is aligned exactly when some arc that is not abandoned has it.
- `narrative_aligned_or_not`: Every event of the period is aligned or unaligned, and never both.
- `narrative_aligned_and_not_count`: The aligned and the unaligned together are as many as the events.
- `narrative_coherence_bounded`: A coherence is from 0 to 1.
- `narrative_fully_coherent_exact`: The coherence is 1 exactly when no event is unaligned.
- `narrative_value_unknown_exact`: The value is unknown exactly when the period has no event.
- `narrative_all_aligned_is_high`: When the period has an event and none is unaligned, the value is high.
- `narrative_none_aligned_is_low`: When the period has an event and none is aligned, the value is low.
- `narrative_abandoned_arcs_align_nothing`: An abandoned arc aligns nothing: with only abandoned arcs, no event is aligned.
- `narrative_chapter_within_exact`: A chapter is counted in a report exactly when every one of its events is in the period.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-10/narrative` |
| Python | `implementations/python/level-10/narrative` |
| Go | `implementations/go/level-10/narrative` |
| Rust | `implementations/rust/level-10/src/narrative.rs` |
| lunna | `implementations/lunna/level-10/narrative.lunna` |
| Reasoning pattern | `implementations/reasoning/level-10/narrative` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/narrative_diff.py`, 800 cases.

## Faults found

22 rows in `BUGS.md`: 11 failed the spec as it stood, 8 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 432, 446, 626 to 644, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- One arc for the whole system, with themes at its origin, trajectory and destination, a momentum from the rate of significant events, and a list of tensions found between events. An arc is started by the caller, there can be several, and nothing looks for contradictions.
- A thematic shift found by the narrative from the themes of the events. A shift is an event of the kind `shift`.
- An event with a significance from 0 to 1, actors and a context, and the types decision, change, failure and recovery. The kinds are milestone, incident, shift and discovery.
- A coherence as the cosine between two vectors. It is a share of words.
- Drift causes found by clustering, each with a weight, and a recommendation. The causes are the events since the arc left its mission.
- A meaning report with the stakeholders and their benefit, layers of why it matters, counterarguments, and existential risks, and the options `meaningDepth` and `arcSensitivity`. A report has a coherence, the events that fit no arc, and the insights listed above.
- meaning() for one chapter or for everything. A report is of a period of time.
- A generated title for each chapter. A chapter is `Chapter N`, with a theme.
- An `endTimestamp` that is null while the chapter is open. The last chapter is `open` and its end is the time of its last event.
- `chapter:opened`, `chapter:closed` and `meaning:assessed`. The events are those listed above.
- Promises: every call is synchronous.
- arc() and drift() throwing with no event, and destroy() throwing the second time. With nothing chronicled there is no arc and no drift, and a second destroy does nothing.

## Spec

`specs/level-10/narrative/SPEC.md`, `specs/level-10/narrative/SCENARIOS.md`
