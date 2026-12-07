# Narrative — Scenarios

Behavioral scenarios that any use of the narrative pattern must satisfy. Rewritten on 7 Dec 2026 to the brick as it is (`specs/level-10/narrative/SPEC.md`).

---

## S1: Every event is kept, in the order of its time
Input/Given: Events of four kinds (milestone, incident, shift, discovery), one of them written down late.
Expected: All are in the story, the late one where its time puts it.
Must NOT: Leave out an event that does not suit the story; change an event once written.

---

## S2: Only a shift ends a chapter, and only when the chapter is long enough
Input/Given: A run of events with two shifts, the first after three events and the second after twelve, with ten as the least length.
Expected: The first shift stays inside its chapter; the second starts a new one.
Must NOT: Cut chapters by time alone; start a chapter at an event that is not a shift.

---

## S3: Every event is in exactly one chapter
Input/Given: Any set of events.
Expected: No event in two chapters, none in no chapter, no empty chapter. With no shift there is one chapter.
Must NOT: Drop events between chapters.

---

## S4: An arc's heading is restated at each event
Input/Given: An arc with an origin and a destination, and three events on it.
Expected: Three statements of where the arc was heading, one after each event; the arc's heading now is the last.
Must NOT: Keep only the latest heading and lose the path.

---

## S5: Drift is measured against the origin and the destination
Input/Given: An arc whose latest heading uses mostly words that are in neither.
Expected: The arc is reported as drifting, with the stray words and the event since which every heading was off.
Must NOT: Report a new arc, a closed arc, or an arc whose heading uses only words of its mission.

---

## S6: Drift is not kept
Input/Given: An arc that drifted and whose next heading is back on its mission.
Expected: It is no longer among the drifting arcs.
Must NOT: Go on reporting a drift that has ended.

---

## S7: A report says what fits no arc
Input/Given: A period with events, some on arcs and some on none.
Expected: The share on arcs, the list of those on none, the incidents not resolved, the arcs done and the arcs drifting.
Must NOT: Count an event on an abandoned arc as fitting; report on a period whose start is not before its end.
