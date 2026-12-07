# SCENARIOS: narrative
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `M(id, t)` is a milestone event with that id and timestamp, `S(id, t)` a shift, `I(id, t)` an incident, `D(id, t)` a discovery, each with a title. `N(min)` is a narrative with chapterMinEvents `min`; `N()` has the defaults. `chapters` is the ids of the events of each chapter. The arc `db` is trackArc("db", "fast database", "reliable database").

## S1: Events are kept in the order chronicled
- N(): chronicle M(e1, 5), then I(e2, 3): events() is [e1, e2]

## S2: Chronicle refuses
- An id already there, an id that is "" or "  \t", a title that is " ", the kind "party", a timestamp that is NaN, infinite or the text "7", and null: chronicle throws; events() and status() are as before and `event:chronicled` is not emitted

## S3: The caller's object is not the history (TypeScript)
- chronicle an object with id "m", then set its id to "changed": events()[0].id is "m", and chronicling another event with id "m" throws

## S4: With no shift there is one chapter
- N() with M(e1, 1) to M(e12, 12): one chapter, with 12 events; its id is ch-1, its title Chapter 1, it is open, its times are 1 and 12, its theme is Progress and Achievement and its summary "12 events chronicled: 12 milestone(s)."
- N() with no event: chapters() is []

## S5: A shift starts a chapter when the one before is long enough
- N(2) with M(a, 1), M(b, 2), S(s, 3), M(c, 4): chapters are [a, b], [s, c]; the first is not open and the second is; their ids are ch-1 and ch-2; the theme of the second is Transition and Change

## S6: A shift joins a chapter that is too short
- N(3) with M(a, 1), M(b, 2), S(s, 3), M(c, 4): chapters are [a, b, s, c]; then S(s2, 5): chapters are [a, b, s, c], [s2]

## S7: A first shift leaves no empty chapter
- N(1) with S(s1, 1): chapters are [s1]; then S(s2, 2), S(s3, 3): chapters are [s1], [s2], [s3]

## S8: The chapters follow the times
- N(1) with M(late, 9), S(s, 5), M(early, 1), M(tie1, 5), M(tie0, 1), in that order: chapters are [early, tie0], [s, tie1, late]
- Then M(more, 10): the second chapter has 4 events without formChapters being called, and the first chapter still has the id ch-1

## S9: formChapters emits, chapters does not
- N(1) with M(a, 1), S(s, 2), listening to `chapter:formed`: chapters() emits nothing; formChapters() gives the same chapters and emits for ch-1 then ch-2

## S10: A bad chapterMinEvents counts as 10
- chapterMinEvents 0, -1, 2.5, NaN or the text "3", nine milestones, then S(s1, 10): one chapter; then S(s2, 11): two chapters

## S11: The words of a text
- tokens("Fast, reliable DATABASE. fast!") is [fast, reliable, database]; tokens("?!") is []; tokens("É é") is [É, é]
- With origin "fast database" and destination "reliable database": the stray words of "Fast ice-cream, fast" are [ice, cream]; the deviation of "fast ice cream" is 2/3; with origin "a" and destination "b", the deviation of "?!" is 0 and that of "c c c a" is 1/2

## S12: A new arc
- N() with e1 and e2: trackArc("speed", "a slow database", "a fast database") has id arc-1, status active, trajectory "a slow database", no event and coherence 1; the next arc is arc-2
- trackArc with a name " ", an origin "" or a destination "\n" throws, and no arc is kept

## S13: Advancing an arc
- advanceArc(arc-1, e1, "a faster database, cached"): the arc has events [e1], that trajectory, coherence 2/4, and the step {e1, "a faster database, cached"}
- advanceArc of e1 again on that arc, of an event "nope", of the arc "arc-9", and with a trajectory "  ": each throws and the arc still has events [e1]
- e1 can be put on arc-2 as well

## S14: A closed arc stays as it is
- completeArc(arc-1) gives status completed; abandonArc(arc-2) gives status abandoned
- completeArc, abandonArc and advanceArc of either then throw, the arcs are as they were, and `arc:updated` is not emitted
- completeArc("arc-9") and abandonArc("arc-9") throw

## S15: The life of a drift
- N() with e1 to e6 and the arc db: detectDrift() is []
- advanceArc(db, e1, "Fast, reliable database."): detectDrift() is []
- advanceArc(db, e2, "selling ice cream"): one drift, of db, with deviation 1, severity high, direction [selling, ice, cream] and causes [e2]
- advanceArc(db, e3, "ice cream and a database"): the drift has deviation 4/5, severity medium and causes [e2, e3]
- detectDrift() twice more: still one drift, and status().arcsDrifting is 1
- advanceArc(db, e4, "reliable database"): detectDrift() is [] and status().arcsDrifting is 0
- advanceArc(db, e5, "database of ice"): the causes are [e5]
- completeArc(db): detectDrift() is []

## S16: A shift event is not a drift
- The arc db advanced with a shift event and the trajectory "reliable database": detectDrift() is []

## S17: The threshold
- An arc with origin "one two three" and destination "four five six seven eight nine ten", advanced once. With driftThreshold 0.3: the trajectory "one two three four five six seven x y z" (3/10) is no drift, "one two three four five six x y z" (3/9) is one
- With driftThreshold 0: "one two three x" is a drift, "one two three" is not. With driftThreshold 1: "x y z" is no drift
- A driftThreshold of -0.1, 1.5, NaN or the text "0.9" counts as 0.3

## S18: The severity
- With driftThreshold 0, origin "one two" and destination "three four": "one two x y z" (3/5) is low, "one x y" (2/3) is medium, "one two x y z v w" (5/7) is medium, "one a b c d e" (5/6) is high

## S19: A report of an empty period
- N(): generateReport("nothing yet", 0, 10) has value unknown, coherenceScore 0, eventsReviewed 0 and the one insight "Nothing was chronicled in the period"

## S20: generateReport refuses
- A title "" or " ", a period 5 to 5 or 6 to 5, and a start or an end that is NaN or infinite: generateReport throws and status().reportsGenerated stays 0

## S21: Coherence and value
- N(2) with M(e1, 1) to M(e10, 10), the arc db advanced with e1 to e7: generateReport("all", 1, 10) has id rpt-1, eventsReviewed 10, coherenceScore 0.7, value high, unaligned [e8, e9, e10], chaptersReviewed 1, arcsTracked 1, driftsDetected 0, and the insights "10 milestone(s) achieved in period" and "3 event(s) of the period fit no arc"
- generateReport("part", 5, 9): eventsReviewed 5, coherenceScore 3/5, value moderate, chaptersReviewed 0
- generateReport("tail", 7.5, 20): value low
- After abandonArc(db), generateReport("all", 1, 10): coherenceScore 0, value low, 10 unaligned, arcsTracked 0; its id is rpt-4

## S22: Coherence is not rounded
- 200 milestones, 199 of them on an arc: coherenceScore is 199/200, below 1, and unaligned is [e200]

## S23: The insights
- N(1) with I(i1, 1), I(i2, 2) resolved, I(i3, 3) not resolved, S(s, 4), D(d, 5), all five put on the arc db with the trajectory "ice cream", and a second arc completed: generateReport("r", 0, 9) has the insights "2 unresolved incident(s) require attention", "1 narrative arc(s) completed", "1 arc(s) drifting -- review mission alignment"; driftsDetected 1 without detectDrift being called, arcsTracked 2, chaptersReviewed 2, value high; and `report:generated` is emitted once
- One discovery, on an arc that stays on its mission: the one insight is "System is operating within expected narrative bounds"

## S24: Status and destroy
- N(1) with three milestones and S(s, 9), one arc advanced off its mission, one report: status is eventsChronicled 4, chaptersFormed 2, arcsTracked 1, arcsDrifting 1, reportsGenerated 1
- destroy(), twice: every count is 0. chronicle then works and the listeners of before hear nothing. The next arc is arc-2 and the next report rpt-2; a new narrative starts at arc-1

## S25: Listeners
- One function subscribed twice, the first unsubscribe called twice: the function still hears once
- A listener that throws, then another: chronicle does not throw and the other hears
- A listener that unsubscribes itself, then another: the other hears

## S26: The rules on random stories
- For 300 random stories of calls (events of the same time, ids given twice, arcs advanced with events not chronicled or already on them, arcs closed and then advanced): the chapters hold every event once, in the order of time; no chapter is empty and only the last is open; every chapter after the first starts with a shift; every chapter but the last is long enough; no shift sits inside a chapter after chapterMinEvents events; an event is on an arc once and was chronicled; a closed arc never changes; the drifts are exactly the active arcs whose deviation is above the threshold, each with the whole last run of events that are off; a deviation and a coherence add up to 1; and a report lists as unaligned exactly the events of its period on no arc that is not abandoned, with the value its coherence gives
