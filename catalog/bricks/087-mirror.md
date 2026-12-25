# 087 · mirror

Level 10 (Self and others) · family: Reflection · introduced 2026-03-19

## What it is

Lets a system see how it decides. A mirror watches one system. Each decision the system traces is kept as it was given: what was decided, the chain of reasoning behind it, and what else could have been decided. From the decisions the mirror finds biases (the same preference again and again) and blind spots (what was never chosen, never tested, or dropped), and it writes journal entries of what it had found at that moment.

## Interface

```
createMirror(config) -> Mirror

Config:
  biasThreshold: number        (how many decisions must show a preference, default 3)
  maxJournalEntries: number    (how many journal entries are kept, default 100)
  now: () -> time              (the clock, default the clock of the language)

mirror.attach(system)                                           -> void
mirror.traceDecision(description, outcome, chain, alternatives?) -> TracedDecision
mirror.detectBiases()                                           -> Bias[]       (the biases now)
mirror.findBlindSpots()                                         -> BlindSpot[]  (the blind spots now)
mirror.writeJournal(title)                                      -> JournalEntry
mirror.decisions()                                              -> TracedDecision[]
mirror.biases()                                                 -> Bias[]       (those of the last detection)
mirror.blindSpots()                                             -> BlindSpot[]  (those of the last search)
mirror.journal()                                                -> JournalEntry[]
mirror.status()                                                 -> Status
mirror.on(event, handler)                                       -> unsubscribe
mirror.destroy()                                                -> void

System:         id, name, domain
ReasoningStep:  id, timestamp, description, evidence: string[], confidence (0 to 1)
TracedDecision: id, systemId, timestamp, description, outcome, chain: ReasoningStep[], alternatives: string[]
Bias:           kind: 'confirmation' | 'recency' | 'anchoring', pattern, frequency,
                affectedDecisions: string[], description
BlindSpot:      kind: 'assumed' | 'unexplored' | 'neglected', subject,
                severity: 'high' | 'medium' | 'low', reason (unexplored), lastConsidered (neglected)
JournalEntry:   id, timestamp, title, reflection, biasesFound, blindSpotsFound, insightCount
Status:         attached, systemId, decisionsTraced, biasesDetected, blindSpotsFound, journalEntries

Events:         'system:attached', 'decision:traced', 'bias:detected', 'blindspot:found', 'journal:written'
```

Names follow each language: `trace_decision`, `find_blind_spots`, `bias_threshold` in Python; `TraceDecision`, `FindBlindSpots`, `WithBiasThreshold` in Go. In Go the calls that can be refused return an error where the others throw, and the alternatives are the last arguments. In TypeScript the subject of a blind spot is named by its kind (`assumption`, `area`, `topic`), an assumed blind spot carries `untested: true`, and an anchoring bias carries its pattern as `anchor` too. The search of blind spots over a list of decisions is `findBlindSpotsIn`, and that of biases `findBiases`; both are plain functions that need no mirror.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

35 theorems in `proofs/lean/Uncode/Level10.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `mi_groups_mem`: What a group holds: a bias of the kind whose decisions are all those of its value, `th` or more.
- `mirror_trace_keeps`: Tracing changes no decision already traced: they are the first part of what is there after.
- `mirror_trace_numbered`: If the decisions so far are numbered 1 to n, tracing one more numbers it n + 1: the numbers stay 1, 2, 3 in the order traced, so no two share a number.
- `mirror_below_threshold_none`: With fewer decisions than the threshold there is no bias.
- `mirror_confirmation_exact`: A confirmation bias is exactly a key that the outcomes of at least `th` decisions have, with all the decisions of that key.
- `mirror_anchoring_exact`: An anchoring bias is exactly a first step that the chains of at least `th` decisions start with, with all the decisions that start so.
- `mirror_shared_exact`: A piece of evidence is shared by three decisions exactly when at least two of them rely on it.
- `mirror_recency_exact`: A recency bias is there exactly when there are at least `th` decisions and the last three share evidence; it is of those three.
- `mirror_biases_ranked`: The biases come most frequent first.
- `mirror_bias_once`: No bias is listed twice: no two have the same kind and share the same thing.
- `mirror_assumed_exact`: An untested assumption is exactly the description of a step, of some decision, with a confidence below 0.3 and no evidence.
- `mirror_unexplored_exact`: An unexplored area is exactly an alternative of some decision that is the outcome of none.
- `mirror_chosen_is_explored`: An alternative that was chosen once is not an unexplored area, however often it was passed over.
- `mirror_neglected_exact`: A neglected topic is exactly, with four decisions or more, the description of a step of the first half of the decisions that no step of the second half has.
- `mirror_spots_by_severity`: The blind spots come most severe first.
- `mirror_spots_once`: No blind spot is listed twice.
- `mirror_last_considered`: The last time a topic was considered is the last decision that has it: no later one does.
- `mirror_fresh_exact`: What is told of is exactly what was found and had not been found before.
- `mirror_told_once`: Nothing is told of twice: once what was found is remembered, finding the same again tells of nothing.
- `mirror_journal_bounded`: The journal never holds more than its capacity.
- `mirror_journal_keeps_newest`: The entry written is the last of the journal, and the journal is the end of what was written.
- `mirror_journal_under_cap`: While the journal is under its capacity nothing is dropped.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-10/mirror` |
| Python | `implementations/python/level-10/mirror` |
| Go | `implementations/go/level-10/mirror` |
| Rust | `implementations/rust/level-10/src/mirror.rs` |
| lunna | `implementations/lunna/level-10/mirror.lunna` |
| Reasoning pattern | `implementations/reasoning/level-10/mirror` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/mirror_diff.py`, 800 cases.

## Faults found

19 rows in `BUGS.md`: 8 failed the spec as it stood, 9 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 433, 447, 594 to 609, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- Wrapping a system's `decide` function so that every decision is traced without the system's doing, detach() restoring it, and several systems on one mirror. Here the system traces its own decisions and a mirror watches one system.
- reflect(): causal chains built by asking "why" up to `traceDepth`, a predictive model of the system and a `selfModelAccuracy`. The chain here is the one the system gives.
- A strength from 0 to 1 for a bias and a severity from 0 to 1 for a blind spot, `blindSpotSensitivity`, and blind spot categories. The frequency and three fixed severities are what the code has.
- A journal entry for each decision, bias and blind spot, with what the system knows, is uncertain of and is unaware of, and a pruning that keeps bias and blind spot entries longer. An entry is written when asked and holds what was last found.
- destroy() that makes every later call throw, and a second destroy() that throws. After destroy the mirror is as new.
- `reflection:complete`. The events are the five above.
- An "availability" bias. The TypeScript types named one and nothing ever made it; the name is gone.

## Spec

`specs/level-10/mirror/SPEC.md`, `specs/level-10/mirror/SCENARIOS.md`
