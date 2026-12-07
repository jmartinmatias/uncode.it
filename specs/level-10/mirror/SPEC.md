# SPEC: mirror

## Purpose
Lets a system see how it decides. A mirror watches one system. Each decision the system traces is kept as it was given: what was decided, the chain of reasoning behind it, and what else could have been decided. From the decisions the mirror finds biases (the same preference again and again) and blind spots (what was never chosen, never tested, or dropped), and it writes journal entries of what it had found at that moment.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name, and this file described a fourth. The TypeScript design was the nearest to this file's purpose and to the reasoning pattern, so it is now the design in every language. What the earlier file asked for and is not here is listed at the end.

## Composed From (Level 9)
- `philosopher`: by intent only. The mirror asks of a system's decisions what the philosopher asks of a system's rules. No code of the philosopher is used.

## Composed From (Level 2)
- `emitter`: the events follow its rules. The mirror keeps its own list of listeners.

## Interface (pseudocode)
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

## Behavior

### Attaching
- A mirror watches one system. attach refuses a system with no id or no name, and refuses while a system is attached.
- Tracing, detecting, searching and writing the journal are refused until a system is attached.

### Tracing
- traceDecision keeps a decision after the others. Its id is `dec-N`, N counting from 1 in each mirror, and it carries the id of the system and the time of the clock.
- It refuses, and keeps nothing, when the chain is empty, when a confidence is not a number from 0 to 1, and (where the language lets such values in) when the description or the outcome is no text, the evidence or the alternatives are not a list of texts.
- What is kept is a copy. Writing afterwards to the lists that were given changes nothing traced. No call of the mirror changes or removes a traced decision, but destroy.
- decisions() gives every decision, oldest first.

### Biases
- The key of an outcome is its first three words, in lower case. Words are split at single spaces.
- A confirmation bias is a key that the outcomes of at least `biasThreshold` decisions have. Its pattern is the key; its decisions are all those of that key.
- An anchoring bias is a first step that the chains of at least `biasThreshold` decisions start with (the step's description). Its pattern is that description; its decisions are all those that start so.
- A recency bias is there when some piece of evidence is relied on by at least two of the last three decisions. Its pattern is those pieces, each once, in the order first seen, joined by ", ". Its decisions are the last three and its frequency is 3.
- With fewer decisions than `biasThreshold` there is no bias of any kind.
- The frequency of a bias is the number of its decisions. The biases come most frequent first. Among those of the same frequency the confirmation ones come first, then the recency one, then the anchoring ones, and within a kind in the order first seen.
- No bias is listed twice.
- A `biasThreshold` that is not a whole number of 2 or more counts as 3.
- detectBiases() looks at the decisions as they are now and returns their biases. After it, biases() is the biases of that moment: a frequency follows the decisions, and a recency bias that the last three decisions no longer show is gone.

### Blind spots
- An assumed blind spot (severity high) is the description of a step with a confidence below 0.3 and no evidence.
- An unexplored blind spot (medium) is an alternative of some decision that is the outcome of no decision. The whole text is compared. An alternative that is chosen once is no blind spot, however often it was passed over.
- A neglected blind spot (low) needs four decisions or more. The decisions are cut in two halves, the first of them the smaller when the count is odd. It is the description of a step of the first half that no step of the second half has. `lastConsidered` is the time of the last decision that had such a step.
- The blind spots come most severe first, and within a kind in the order first seen. None is listed twice.
- findBlindSpots() looks at the decisions as they are now and returns their blind spots. After it, blindSpots() is the blind spots of that moment.

### Telling
- detectBiases() emits `bias:detected` for each bias this mirror had never found before, and findBlindSpots() emits `blindspot:found` in the same way. They are emitted once all is in place.
- Two biases are the same when they have the same kind and the same pattern; there is one recency bias, whatever evidence it is about. Two blind spots are the same when they have the same kind and subject.
- A bias that grows is not told of again. One that goes and comes back is not told of twice.

### Journal
- writeJournal(title) refuses an empty title. The entry's id is `jrn-N`, N counting from 1 in each mirror.
- An entry holds the biases and the blind spots as they were last found: those of biases() and blindSpots() at that moment, all of them. Writing the journal looks for nothing itself. `insightCount` is how many there are.
- The journal keeps the last `maxJournalEntries` entries, oldest first. The entry just written is always kept.
- A `maxJournalEntries` that is not a whole number of 1 or more counts as 100.

### Status, events, destroy
- status() says whether a system is attached and which, and counts the decisions, the biases of the last detection, the blind spots of the last search, and the journal entries kept.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the system, the decisions, what was found and told of, the journal and the listeners. The mirror is then as new: it can attach again, and the numbers start again from 1.

### Limits
- The mirror does not wrap a system. A decision is seen only when the system calls traceDecision.
- The key of an outcome is lowered as each language lowers text. The three agree on ASCII and on most letters; they differ on a few (the Turkish dotted capital I, for one).
- What is handed out cannot be used to change the mirror: in TypeScript it is frozen, in Python it is frozen dataclasses holding tuples, and Go hands out copies.
- The clock is the language's own: milliseconds in TypeScript, seconds in Python, a `time.Time` in Go.
- The journal drops its oldest entries past the capacity. The decisions are kept without limit, the journal entries are not. (The reasoning pattern asked for a journal that never loses an entry until 7 Dec 2026; it now says what the brick does.)
- In Go a threshold or capacity is a whole number by its type, so only "below 2" and "below 1" are counted as the default.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level10.lean`, section `mirror`), where outcomes, alternatives, step descriptions and evidence are numbers, a confidence is in hundredths, and the key of an outcome is any function. The code is tested against these rules and compared with the Lean definitions on random runs by `scripts/mirror_diff.py`; it is not proved.

- `mirror_trace_keeps`, `mirror_trace_numbered`: tracing changes no decision already traced, and the decisions are numbered 1, 2, 3 in the order traced, so no two share a number.
- `mirror_below_threshold_none`: with fewer decisions than the threshold there is no bias.
- `mirror_confirmation_exact`: a confirmation bias is exactly a key that the outcomes of at least the threshold of decisions have, with all the decisions of that key.
- `mirror_anchoring_exact`: the same for the first step of the chains.
- `mirror_shared_exact`: a piece of evidence is shared by three decisions exactly when at least two of them rely on it.
- `mirror_recency_exact`: a recency bias is there exactly when there are at least the threshold of decisions and the last three share evidence; it is of those three.
- `mirror_biases_ranked`, `mirror_bias_once`: the biases come most frequent first, and no two have the same kind and pattern.
- `mirror_assumed_exact`: an assumed blind spot is exactly the description of a step with a confidence below 0.3 and no evidence.
- `mirror_unexplored_exact`, `mirror_chosen_is_explored`: an unexplored blind spot is exactly an alternative that is the outcome of no decision; one that was chosen once is none.
- `mirror_neglected_exact`: a neglected blind spot is exactly, with four decisions or more, a topic of the first half that the second half lacks.
- `mirror_spots_by_severity`, `mirror_spots_once`: the blind spots come most severe first, and none is listed twice.
- `mirror_last_considered`: the last time a topic was considered is the last decision that has it; no later one does.
- `mirror_fresh_exact`, `mirror_told_once`: what is told of is exactly what was found and had not been found before, and once it is remembered, finding the same again tells of nothing.
- `mirror_journal_bounded`, `mirror_journal_keeps_newest`, `mirror_journal_under_cap`: the journal never holds more than its capacity, the entry written is its last and the journal is the end of all that was written, and under the capacity nothing is dropped.

Not in the model: attaching and its refusals, the checks of what is traced, events being heard (the comparison counts them), the copies handed out, destroy (the comparison covers it), and time.

No rule clear enough to prove:
- That a "confirmation", "recency" or "anchoring" bias, as found here, is a bias of the system in any deeper sense. The rules say exactly which decisions make the mirror report one, not that the report is right.
- The key of an outcome being its first three words. It is a choice; the model takes the key as any function.
- The line of 0.3 for a weak step, the window of three decisions, the cut in two halves, and the three severities. They are fixed numbers of the code; the rules are stated with them.
- The text of a description, a reason and a reflection.

## Asked for by the earlier file and not here
- Wrapping a system's `decide` function so that every decision is traced without the system's doing, detach() restoring it, and several systems on one mirror. Here the system traces its own decisions and a mirror watches one system.
- reflect(): causal chains built by asking "why" up to `traceDepth`, a predictive model of the system and a `selfModelAccuracy`. The chain here is the one the system gives.
- A strength from 0 to 1 for a bias and a severity from 0 to 1 for a blind spot, `blindSpotSensitivity`, and blind spot categories. The frequency and three fixed severities are what the code has.
- A journal entry for each decision, bias and blind spot, with what the system knows, is uncertain of and is unaware of, and a pruning that keeps bias and blind spot entries longer. An entry is written when asked and holds what was last found.
- destroy() that makes every later call throw, and a second destroy() that throws. After destroy the mirror is as new.
- `reflection:complete`. The events are the five above.
- An "availability" bias. The TypeScript types named one and nothing ever made it; the name is gone.
