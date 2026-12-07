# SPEC: narrative

## Purpose
Keeps the story of a system across time. The events of the system are chronicled, each with its time. The narrative puts them in chapters, a chapter ending where the story turns to something else. An arc says where a part of the system started, where it is heading now and where it means to go; the narrative names the arcs whose heading has left that mission (drift), with where they are heading instead and since which events. A report says how much of a period fits an arc, which events fit none, and whether the period was of value.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name, and this file described a fourth. The TypeScript brick had the parts this file's purpose names (a chronicle, chapters, arcs with an origin, a trajectory and a destination, drift, a report), so its shape is now the design in every language. Its parts that went against the purpose were replaced: the chapters were cut every ten events and are now cut where a shift comes; the words of a heading were cut at spaces only; a drift was counted again each time it was looked for; and the progress of an arc, a number that rose with every call and measured nothing, is gone. What the earlier file asked for and is not here is listed at the end.

## Composed From
Nothing at run time: the narrative imports no other brick. The words of a text are cut by the rule of the `transcender` (level 9), and the listeners follow the rules of the `emitter` (level 2).

## Interface (pseudocode)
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

## Behavior

### Chronicle
- chronicle refuses an event that is not an event at all, an id or a title that is empty or blank, a kind that is not one of the four, a timestamp that is not a number (also NaN and infinite), and an id already there. A refused event changes nothing and emits nothing.
- The events are kept in the order they were chronicled. No call takes one away or changes it: in TypeScript a copy that cannot be changed is kept, so what the caller does to its own object afterwards changes no history.
- An event may be chronicled late: its timestamp says where it belongs in the story, not the order of the calls.
- Only the kind, the id, the timestamp and, for an incident, `resolved` are read. The other fields are kept as given.

### Chapters
- The chapters are worked out from the events each time they are asked for, so they are never stale. The events are taken in the order of their timestamps, those of the same timestamp in the order chronicled.
- A shift event starts a new chapter when the chapter before it has at least `chapterMinEvents` events. Otherwise it joins that chapter. No other event starts a chapter.
- So: every event is in exactly one chapter; no chapter is empty; every chapter after the first starts with a shift; every chapter but the last has at least `chapterMinEvents` events; a shift that is inside a chapter came when the chapter was still too short; with no shift there is one chapter; with no event there is none.
- A chapter is `ch-N` and `Chapter N` by its place, counting from 1. Only the last is `open`. Its times are those of its first and last event.
- The theme of a chapter is that of the kind most of its events have, the kind that comes first in the chapter among equals: `Progress and Achievement` (milestone), `Challenges and Resolution` (incident), `Transition and Change` (shift), `Exploration and Learning` (discovery). The summary counts the events of each kind.
- A `chapterMinEvents` that is not a whole number from 1 counts as 10.
- chapters() emits nothing. formChapters() gives the same chapters and emits `chapter:formed` for each, in order.
- An event chronicled late can change every chapter after its place, and so their ids.

### Arcs
- trackArc refuses a name, an origin or a destination that is empty or blank. A new arc is `active`, has no event, and its trajectory is its origin. Arcs are `arc-1`, `arc-2` and so on, each narrative counting its own, and the count goes on after destroy(): an id is never given twice.
- advanceArc puts an event on an arc, with the trajectory: where the arc is heading after that event. It refuses, in this order, an arc that is not there, an arc that is not active, an event that was not chronicled, an event already on that arc, and a trajectory that is empty or blank. One event can be on several arcs.
- The trajectory of an arc is the one given with its last event. The steps keep the trajectory given with each event.
- completeArc and abandonArc close an active arc. They refuse an arc that is not there or not active. A closed arc is changed by no call.
- A refused call changes nothing and emits nothing. `arc:updated` is emitted for each arc started, advanced or closed.

### Words, deviation and coherence
- The words of a text: the letters A to Z are made small, and every other character below U+0080 that is not a letter or a digit ends a word. A word counts once.
- The mission of an arc is the words of its origin and of its destination. A stray word of a trajectory is a word of it that is not of the mission.
- The deviation of a trajectory is its stray words over its words: from 0 to 1, 0 when every word is of the mission, and 0 when it has no word. The `coherence` of an arc is the rest: the words of its trajectory that are of the mission over its words, and 1 when it has no word.

### Drift
- An arc drifts when it is active and the deviation of its trajectory is above `driftThreshold`. A deviation equal to the threshold is no drift.
- detectDrift gives one drift for each arc that drifts now, in the order of the arcs, and emits `drift:detected` for each. It keeps nothing: an arc that comes back to its mission is no longer among the drifts, and looking twice counts nothing twice.
- `direction` is the stray words of the trajectory, in the order they come: what the arc is drifting toward.
- `causes` is the events of the last unbroken run of steps whose trajectory deviates above the threshold: since when the arc is off its mission. The last event of the arc is always one of them, and the step just before the run, when there is one, is on the mission.
- `severity` is `high` when the deviation is above 4/5, `medium` when it is above 3/5, else `low`.
- So: a new arc does not drift; an arc whose trajectory has only words of its mission does not drift, whatever the threshold; a closed arc does not drift; with a threshold of 1 nothing drifts; with a threshold of 0 one stray word is a drift.
- A `driftThreshold` that is not a number from 0 to 1 counts as 0.3.

### Report
- generateReport refuses a title that is empty or blank, a start or an end that is not a number (also NaN and infinite), and a start that is not before the end. A refused report is not counted and emits nothing.
- The events of the period are those whose timestamp is from `start` to `end`, both counted.
- An event is aligned when it is on an arc that is not abandoned. `unaligned` lists the others, in the order chronicled. `coherenceScore` is the aligned over the events of the period, and 0 when the period has none.
- `value` is `unknown` when the period has no event; else `high` from a coherence of 0.7, `moderate` from 0.4, and `low` below. `valueAssessment` says the same in a sentence.
- `chaptersReviewed` counts the chapters, as they are now, whose events are all in the period. `arcsTracked` counts the arcs not abandoned. `driftsDetected` counts the arcs that drift now, whether detectDrift was called or not.
- `insights` names, when there are any: the milestones of the period, its incidents not resolved (an incident is resolved only when `resolved` is true), its events that fit no arc, the arcs completed, the arcs drifting; that nothing was chronicled in the period; and, with nothing else to name, that the system is within its bounds.
- Reports are `rpt-1`, `rpt-2` and so on. `timestamp` is the time of day the report was made (milliseconds in TypeScript, seconds in Python, a `time.Time` in Go). `report:generated` is emitted last.

### Status, events, destroy
- status() counts the events chronicled, the chapters as they are now, the arcs, the arcs that drift now, and the reports made.
- events() and arcs() give a new list each time, oldest first.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the events, the arcs, the count of reports and the listeners. The narrative can be used again after it, and a second destroy does nothing.

### Limits
- A shift is what the caller says is one. The narrative does not find the turns of a story by itself.
- Every word counts, also `a`, `the` and `of`: with the mission `fast database` and `reliable database`, the trajectory `a reliable database` has a deviation of 1/3.
- Only the letters A to Z are made small, and a word must be the same to be shared: `databases` is not `database`. Characters from U+0080 on never end a word.
- An event cannot be changed once chronicled, so an incident chronicled as not resolved stays so. Its resolution is another event.
- Two timestamps are compared as numbers. What unit they are in is the caller's.
- In Go a chapter handed out shares its events with nothing, and an arc its steps with nothing. In Python the events, chapters, arcs, drifts and reports handed out cannot be changed. In TypeScript the lists handed out are new, and an event cannot be changed.
- Everything is synchronous. In Go the narrative is safe for use from several goroutines, and a listener may call it.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level10.lean`, section `narrative`), where events, arcs and words are numbers, a time is a number, a deviation and a coherence are fractions, and the threshold is the fraction `tn / td`. The code is tested against these rules and compared with the Lean definitions on random stories by `scripts/narrative_diff.py`; it is not proved.

- `narrative_chapters_keep_every_event`, `narrative_chapters_hold_the_events`: the chapters, one after the other, are the events in the order of their time; every event chronicled is in them, as often as it was chronicled.
- `narrative_chapters_in_time_order`: read from the first chapter to the last, no event comes before an earlier one.
- `narrative_no_empty_chapter`, `narrative_no_event_no_chapter`: no chapter is empty, and with no event there is no chapter.
- `narrative_later_chapter_starts_with_shift`: every chapter after the first starts with a shift.
- `narrative_closed_chapter_long_enough`: every chapter but the last has at least `chapterMinEvents` events.
- `narrative_shift_inside_came_early`: a shift inside a chapter came when the chapter had fewer events than that. So a shift that comes when the chapter is long enough always starts one.
- `narrative_no_shift_one_chapter`: with no shift, one chapter holds every event.
- `narrative_event_ids_unique`, `narrative_arc_ids_unique`: after any calls, no two events and no two arcs have the same id.
- `narrative_arc_holds_event_once`, `narrative_arc_events_were_chronicled`: after any calls, no event is on one arc twice, and every event on an arc was chronicled.
- `narrative_events_stay`: no call takes an event away or changes the order of the events.
- `narrative_closed_arc_stays`: an arc that is completed or abandoned is changed by no call.
- `narrative_unknown_event_changes_nothing`: putting on an arc an event that was not chronicled changes nothing.
- `narrative_stray_exact`, `narrative_stray_once`: a word is stray exactly when it is of the trajectory and not of the mission, and it is listed once.
- `narrative_deviation_bounded`, `narrative_no_deviation_exact`: a deviation is from 0 to 1, and it is 0 exactly when every word of the trajectory is of the mission.
- `narrative_drift_exact`: the drifts are exactly the active arcs whose deviation is above the threshold.
- `narrative_on_mission_never_drifts`, `narrative_new_arc_does_not_drift`, `narrative_closed_arc_never_drifts`: an arc with only words of its mission, an arc with no event, and a closed arc, do not drift.
- `narrative_threshold_one_no_drift`, `narrative_lower_threshold_keeps_drifts`: with a threshold of 1 or more nothing drifts, and under a lower threshold every drift is still one.
- `narrative_causes_are_on_the_arc`, `narrative_causes_are_all_off`, `narrative_causes_are_the_whole_run`, `narrative_drift_has_a_cause`: the causes are events of the arc; each of their steps is off the mission; they are the end of the steps, and the step just before them is on the mission; and an arc that drifts has at least one.
- `narrative_severity_exact`: the severity is high exactly above 4/5 and low exactly up to 3/5.
- `narrative_period_exact`: the events of a period are exactly the events chronicled whose time is in it.
- `narrative_aligned_exact`, `narrative_aligned_or_not`, `narrative_aligned_and_not_count`: an event is aligned exactly when an arc not abandoned has it; every event of the period is aligned or unaligned, never both; and the two together are as many as the events.
- `narrative_coherence_bounded`, `narrative_fully_coherent_exact`: a coherence is from 0 to 1, and it is 1 exactly when no event is unaligned.
- `narrative_value_unknown_exact`, `narrative_all_aligned_is_high`, `narrative_none_aligned_is_low`: the value is unknown exactly when the period has no event; high when it has events and all are aligned; low when it has events and none is.
- `narrative_abandoned_arcs_align_nothing`: with only abandoned arcs, no event is aligned.
- `narrative_chapter_within_exact`: a chapter is counted in a report exactly when every one of its events is in the period.

Not proved, part by part:
- Events of the same timestamp staying in the order chronicled. The comparison and the tests cover it.
- The words of a text. In the model an origin, a destination and a trajectory are given as lists of words; how a text is cut into words is tested and compared, with capitals, repeated words and several separators.
- The theme and the summary of a chapter, its id, title and `open`. The tests cover them; they are not in the model.
- The description of a drift, the insights and the sentence of the value. They are generated text.
- The refusals that the model does not have: blank texts, a kind that is not known, a timestamp or a period that is not a number. The tests cover them.
- The events emitted, the count of reports, destroy and the time of a report.
- That the deviation means anything. Sharing words with the mission is a guess at staying on it, not a measure of it: a trajectory can use the words of the mission and mean something else. The same holds for the coherence of a report, which says how many events were put on an arc, not whether they belonged there, and for the value made from it.

## Asked for by the earlier file and not here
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
