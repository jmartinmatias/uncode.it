# SCENARIOS: discoverer
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `reg(prims)` is a registry with id "r" listing `prims`; `P(name, level, deps)` is a primitive.

## S1: A pair two primitives compose from is a gap
- d.addRegistry(reg([P("x", 1, ["a","b","c"]), P("y", 1, ["a","b","d"])])); d.scan() gives one gap: pair ["a","b"], frequency 2, suggestedName "a-b", suggestedLevel 1

## S2: Below the threshold there is no gap
- Same registry with gapThreshold 3: d.scan() is []

## S3: A name listed twice counts once
- reg([P("x", 1, ["a","a","b","d"])]): d.scan() is [] (no pair of "a" with itself, and "a"+"b" seen once)

## S4: A covered pair is no gap
- S1's registry plus P("ab", 2, ["b","a"]): d.scan() is []

## S5: A taken name is no gap
- S1's registry plus P("a-b", 2, []): d.scan() is []

## S6: Most frequent first, ties by name
- Pairs c+d seen 3 times, a+b and m+n twice: gaps come as c+d, a+b, m+n

## S7: The level is one above the highest of the two
- S1's registry plus P("a", 3, []) and P("b", 5, []): the gap's suggestedLevel is 6

## S8: Registry ids
- addRegistry with id "" throws; adding id "r" twice throws; removeRegistry("r") is true, then false

## S9: Registries are counted together
- One registry holds x, another holds y (as in S1): after adding the first, scan() is []; after the second, scan() gives a+b

## S10: A second scan tells of nothing new
- S1; scan() again returns [] and emits no `gap:detected`; gaps() still has the gap

## S11: The gaps follow the registries
- S1 with a registry that lists a growing array; add P("z", 1, ["a","b","e"]) and scan: gaps()[0].frequency is 3; add P("ab", 2, ["a","b"]) and scan: gaps() is []

## S12: One proposal for a gap
- S1; d.propose() returns one draft with id "proposal-1", name "a-b", composesFrom ["a","b"]; d.propose() again returns []

## S13: A rejected gap is not proposed again
- S12 with a council that rejects; submit; d.propose() returns [] and proposals() has one entry

## S14: No council, no decision
- S12 with no council: d.submit("proposal-1") throws; the proposal is still a draft with no score

## S15: Accepted
- Council returns { accepted: true, score: 0.8 }: status 'accepted', evaluationScore 0.8, events `proposal:submitted` then `proposal:accepted`

## S16: Rejected by the council
- Council returns { accepted: false, score: 0.9, feedback: "no" }: status 'rejected', rejectionReason "no"

## S17: Rejected by the score
- acceptanceThreshold 0.8, council returns { accepted: true, score: 0.79 }: status 'rejected', reason says the score is below the threshold

## S18: A score that is not a number does not accept
- Council returns { accepted: true, score: NaN }: status 'rejected', no evaluationScore, reason "No score given"

## S19: Decided is final
- After S15, d.submit("proposal-1", rejectingCouncil) throws and the proposal is still accepted

## S20: A council that fails decides nothing
- Council throws: submit throws the same error, the proposal is a draft again, and a later submit with a working council decides it

## S21: Unknown proposal
- d.submit("proposal-9", council) throws

## S22: The status adds up
- Two gaps, both proposed, one accepted: status() is { registries: 1, gaps: 2, proposals: 2, draft: 1, submitted: 0, accepted: 1, rejected: 0 }

## S23: Destroy
- After destroy(): status() is all zeros and propose() returns []
