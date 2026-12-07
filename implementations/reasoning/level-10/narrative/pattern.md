---
reviewed: 2026-12-07
---

# Narrative — Reasoning Pattern

## Pattern
Keep the story of a piece of work as it happens: write down each event with its time, cut the events into chapters where the story turns, and for each line of work say where it started, where it is heading now and where it means to go. Then check whether "heading now" still matches "means to go".

## Structure
```
Given: [events with their times, each a milestone, an incident, a shift or a discovery; and arcs, each with an origin and a destination]
Apply: [order the events by time; start a new chapter at a shift once the chapter is long enough; after each event on an arc, restate where the arc is heading; compare that with its origin and destination]
Yield: [chapters with a theme, arcs with their path, the arcs that have drifted and since when, and a report on a period]
```

## When to Use
- When a long run of events must be understood as a whole
- When you need to say which phase the work is in
- When a line of work may have wandered from what it set out to do
- When someone who was not there needs the account

## How It Works
1. Chronicle each event with its time and its kind. An event written down late still goes where its time puts it. An event is never changed afterwards; a correction is another event.
2. Form chapters. Only a shift starts a new chapter, and only when the chapter before it has enough events (ten by default). A shift that comes too early stays inside its chapter. You say what a shift is; the pattern does not find the turns for you.
3. Name a chapter's theme by the kind most of its events have: progress, challenges, transition, or exploration.
4. Track an arc: a name, an origin, a destination. Each time an event belongs to it, restate in a sentence where the arc is heading.
5. Detect drift: an arc drifts when too many words of "where it is heading" belong neither to its origin nor to its destination. The drift says which words, and since which event.
6. Report on a period: how many of its events are on some arc, which are on none, which incidents are not resolved, which arcs are done and which drift.

## Example
A team sets out to build "a fast database". Arc: origin "a prototype of a fast database", destination "a fast database in production". After the fifth event the team restates its heading as "a dashboard for customer analytics". None of those words is in the origin or the destination, so the arc drifts, and the drift names the event after which every restatement was off the mission. The team had not decided to build a dashboard. Each step was small. The restated heading, set beside the destination, shows the sum.

## Failure Modes
- A chapter boundary is only as good as the shift you declared; declare none and there is one chapter
- Drift is counted in words: "databases" is not "database", and "a" and "the" count as words too
- An arc can drift for a good reason; the drift is a question, not a fault
- Events on no arc lower the report's score even when they matter
- Telling the story instead of doing the work

## Composes With
- **mirror**: the mirror's decisions are events the narrative can chronicle
- **empathy**: the same events read differently to different people
- **philosopher**: asks whether the destination is still the right one

## Narrative Fidelity & Interpretation Bounds
1. **The events come first.** Every event is in exactly one chapter, and none is left out or changed to make the story cleaner.
2. **The heading is restated, not assumed.** An arc's path is the list of what was said after each event, so a change of direction has a place and a date.
3. **Drift is measured against what was written down at the start,** not against what the work has since become.

## Antidote
**data-pipeline** — When the account drifts from the facts, go back to the events in order, with no chapters and no arcs. Sometimes the right account is a table.
