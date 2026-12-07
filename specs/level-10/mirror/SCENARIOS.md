# SCENARIOS: mirror
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `m` is a mirror attached to a system, with a clock that says 1, 2, 3 and so on. `trace(outcome, first, evidence, alternatives, confidence)` traces a decision of one step whose description is `first`; what is left out is "look", no evidence, no alternatives and 0.8.

## S1: Nothing works before attaching
- A new mirror: traceDecision, detectBiases, findBlindSpots and writeJournal throw; status() says attached false, systemId ""

## S2: A system needs an id and a name
- attach with id "", with name "", or with no system throws

## S3: One mirror, one system
- m.attach of a second system throws; status().systemId is still the first; `system:attached` was heard once

## S4: A decision is kept as given and numbered
- m.traceDecision("Pick framework", "chose React", [two steps], ["Vue", "Svelte"]) has id "dec-1", the system's id, timestamp 1, both steps and both alternatives; the next has id "dec-2"; another mirror starts again at "dec-1"

## S5: A traced decision is a copy
- Trace with a chain list and an alternatives list, then add a step to the chain list, add evidence, add an alternative: m.decisions() shows the decision as it was traced

## S6: What is traced is checked
- An empty chain, a confidence of NaN, 1.5 or -0.1, an outcome that is no text, an alternative that is no text: each throws, nothing is kept, and the next good decision has the next number

## S7: The key of an outcome
- "Chose Option A now" has the key "chose option a"; "GO" has "go"; "a  b c" (two spaces) has "a  b"

## S8: A confirmation bias needs the threshold
- trace("ship it now"), trace("ship it now"), trace("wait"): detectBiases() is []
- then trace("Ship it NOW please"): one bias, kind confirmation, pattern "ship it now", frequency 3, affectedDecisions dec-1, dec-2, dec-4

## S9: A bad threshold counts as three
- biasThreshold 1, 0, -3, 2.5 or NaN: two decisions of one outcome give no bias, three give one
- biasThreshold 2: two decisions of one outcome give a confirmation bias of frequency 2

## S10: Every pattern, most frequent first
- biasThreshold 2, outcomes p, q, p, q, q with different first steps: confirmation q (3), then confirmation p (2)

## S11: An anchoring bias
- First steps "same premise", "same premise", "other" with different outcomes: no bias; a fourth decision starting with "same premise": anchoring, pattern "same premise", frequency 3

## S12: A recency bias is evidence in two of the last three
- Evidence of four decisions: [old], [x], [y, z, y], [z, y]: recency, pattern "y, z", frequency 3, affectedDecisions dec-2, dec-3, dec-4 (the evidence is shared by the last two only)
- Two more decisions with no evidence: no recency bias

## S13: The order among biases
- Three decisions with outcome "same", first step "premise", evidence [e]: confirmation, recency, anchoring, in that order (all of frequency 3)
- A fourth with no evidence: confirmation (4), anchoring (4), recency (3)

## S14: Below the threshold there is nothing
- biasThreshold 5, four decisions that all share evidence: detectBiases() is []

## S15: A bias is listed once and told of once
- Three decisions of outcome "same"; detectBiases() three times: biases() has one bias, and `bias:detected` was heard once
- A fourth decision of "same" and detectBiases(): not heard again, and the bias's frequency is 4
- Three decisions of "other thing" and detectBiases(): heard once more, for the new bias

## S16: An untested assumption
- Steps: confidence 0.1 with evidence; 0.3 with none; 0.29 with none: one blind spot, kind assumed, about the third, severity high

## S17: An unexplored area
- trace("a", alternatives [b, c, b]); trace("c", alternatives [a, d]): unexplored b and d, in that order, each once, severity medium

## S18: A blind spot can go
- After S17's kind of run, a decision with outcome "b": findBlindSpots() no longer lists b

## S19: A neglected topic
- First steps security, cost, speed: nothing neglected (three decisions)
- A fourth with first step cost: neglected "security", severity low
- First steps security, cost, security, speed, cost, speed: neglected "security" with lastConsidered 3 (the time of the third decision)

## S20: Most severe first
- A run with a neglected topic, an alternative never chosen and a step of confidence 0 with no evidence: findBlindSpots() gives assumed, unexplored, neglected, with severities high, medium, low

## S21: A blind spot is listed once and told of once
- Two decisions with the same weak step and the same alternative never chosen; findBlindSpots() twice: two blind spots, `blindspot:found` heard twice in all

## S22: A journal entry holds what was last found
- writeJournal("") throws
- With no decision: the entry has id "jrn-1", insightCount 0, and its reflection says that no decision was traced
- With four decisions and nothing looked for: insightCount 0
- After detectBiases() and findBlindSpots() found 3 biases and 8 blind spots: the entry has all of them and insightCount 11

## S23: The journal keeps the last entries
- maxJournalEntries 2, entries "Entry 1", "Entry 2", "Entry 3": journal() is "Entry 2", "Entry 3"; `journal:written` was heard three times
- maxJournalEntries 0, -1, NaN or 1.5: counts as 100, two entries written are both kept

## S24: What is handed out cannot change the mirror
- Writing to a decision, bias, blind spot or journal entry that the mirror handed out either fails or changes only the caller's copy

## S25: Destroy makes the mirror as new
- After decisions, a detection, a search and an entry, m.destroy(): status() is all zero and not attached, journal() is empty, earlier listeners hear nothing more
- Then attach another system and trace three decisions of one outcome: the first has id "dec-1" and the new system's id, and detectBiases() tells of the bias again

## S26: Listeners
- One function subscribed twice, one of the two unsubscribed twice: the other still hears
- A listener that throws: the others hear and traceDecision returns as usual
- A listener that unsubscribes itself: the next listener is not skipped
