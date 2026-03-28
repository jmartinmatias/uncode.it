---
reviewed: 2026-03-28
level: L5
type: complete-form
uncode_analog: event-handler
---

# Speech — L5 Storytelling Primitive

## Primitive
The live, time-bound, single-occurrence form in which a speaker uses story to change a room; oral narrative for an assembled audience.

## Role
Speech is storytelling under the highest-stakes constraint: it happens once, in real time, to a room that cannot pause or reread. The speech has no corrections, no second draft, no opportunity to explain a misunderstanding. Everything that works must work in the moment of delivery. The speech uses story to move an audience — to shift their understanding, their emotion, their conviction — in a compressed window. The best speeches are remembered for decades; most speeches are forgotten before the next speaker begins.

## Properties
- **Single-occurrence** — the speech happens once; it cannot be revised mid-delivery
- **Audience-calibrated** — the speech is written for a specific audience in a specific context; a speech that ignores its room fails
- **Oral** — the speech is written to be heard, not read; its rhythms and structures are for the ear
- **Time-bounded** — the speech has a fixed window; everything must fit within it
- **Landing-critical** — the speech's close is its most important moment; the audience carries the landing into their lives

## Behavior
```
Given: a room of people who need to be moved, and a window of time
Apply: open with a story that creates identification; build through the speech's argument or narrative; land with a close that the audience carries out the door
Yield: a room that is different from when it entered — thinking differently, feeling differently, ready to act differently
```

## Interactions
- Composes with: `open`, `land`, `close`, `three-act`, `voice` — speech uses all narrative operations but in the oral mode; three-act at the speech scale; voice must carry live
- Conflicts with: `lecture` — information delivery without story structure; the room receives but is not moved

## Failure Modes
- **Written for readers** — a speech that uses written-language rhythms rather than oral-language rhythms
- **Room-ignorant** — a speech that does not account for who is in the audience and why they are there
- **Landing failure** — a speech that builds and then fails to close; the audience leaves without the meaning
- **Story without argument** — a speech full of stories that does not add up to a claim or invitation

## Composes Into
- `oral-story` — the speech is the formal version of oral storytelling
- `oral-tradition` — the evolution era that is the ancestor of the speech form
- `pressfield` — the school most concerned with the courage required to stand and deliver

## uncode.it Analog
**event-handler** — Speech is a narrative `event handler`: a function registered to execute at a specific event (the speaking occasion) with a specific context (this audience, this room, this moment), that runs once when the event fires and must handle everything within its own execution context. Just as an event handler cannot pause and wait for a better moment, the speech cannot pause and recover. The function either handles the event correctly in one execution — or it doesn't.
