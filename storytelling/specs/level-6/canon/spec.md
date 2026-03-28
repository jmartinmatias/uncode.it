---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: source-of-truth
---

# Canon — L6 Storytelling Primitive

## Primitive
The authoritative set of facts about a story-world; the agreed truth against which all expressions of the world are measured.

## Role
Canon is the governance system of a story-world. It determines what is officially true — what events happened, what characters did, what the world's rules are — and therefore what all subsequent stories must not contradict. Canon creates consistency across a franchise or tradition and provides the audience with reliable knowledge about the world. Canon also creates the stakes of contradiction: a canon violation is not just a mistake but a betrayal of the audience's accumulated knowledge and investment.

## Properties
- **Authoritative** — canon is the official record; what is canonical is true in the world
- **Hierarchical** — some canonical sources rank higher than others when they conflict
- **Expandable** — new stories can add to canon without violating it
- **Violable only with consequence** — departing from canon requires either retcon or the acknowledgment of inconsistency
- **Audience-shared** — canon is meaningful only because the audience knows it and trusts it

## Behavior
```
Given: a story-world with multiple expressions across time and possibly across creators
Apply: establish and maintain the authoritative record of what is true in the world
Yield: a consistent world that audiences can trust — their accumulated knowledge is not arbitrarily invalidated
```

## Interactions
- Composes with: `story-world`, `archive`, `franchise`, `lore` — canon is the authoritative selection within the story-world; archive is where it is stored; franchise governance manages it; lore is the sub-canonical detail
- Conflicts with: `retcon` — the revision of established canonical facts; a necessary but disruptive operation

## Failure Modes
- **Canon inconsistency** — official sources contradicting each other; the audience cannot determine what is true
- **Abandoned canon** — a franchise that stops maintaining canonical consistency
- **Over-strict canon** — a canon so rigid it prevents any creative evolution
- **Canon without governance** — no clear authority determining what is and is not canonical

## Composes Into
- `franchise` — franchise governance is largely canon governance
- `transmedia` — transmedia coherence depends on shared canon
- `lore` — lore operates below the level of canon but must not contradict it

## uncode.it Analog
**source-of-truth** — Canon is the narrative `single source of truth`: the authoritative record that all other systems must synchronize with and not contradict. Just as a single source of truth in a data architecture means there is one authoritative version of any fact and all other representations are derived from it, canon means there is one authoritative version of story-world facts and all expressions of the world are derived from it. Conflicts with the source of truth are errors; conflicts with canon are violations.
