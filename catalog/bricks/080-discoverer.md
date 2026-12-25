# 080 · discoverer

Level 8 (Intelligence) · family: Reflection · introduced 2026-03-19

## What it is

Finds primitives that are missing. A gap is two primitives that are often composed together while no primitive is dedicated to the pair. The discoverer finds the gaps in the registries it is given, makes one proposal for each gap, and has a council decide each proposal.

## Interface

```
discoverer(config) -> Discoverer

Config:
  gapThreshold: number            (how many primitives must compose from a pair, default 2)
  council: Council                (who decides when submit is given none)
  acceptanceThreshold: number     (the least score that accepts, default 0.6)

discoverer.addRegistry(registry)        -> void      (registry: an id and list() -> Primitive[])
discoverer.removeRegistry(id)           -> boolean
discoverer.scan()                       -> Gap[]     (the gaps never found before)
discoverer.gaps()                       -> Gap[]     (the gaps of the last scan)
discoverer.propose()                    -> Proposal[] (the new proposals)
discoverer.proposals()                  -> Proposal[]
discoverer.submit(proposalId, council?) -> Proposal
discoverer.submitAll(council?)          -> Proposal[]
discoverer.status()                     -> Status
discoverer.on(event, handler)           -> unsubscribe
discoverer.destroy()                    -> void

Primitive:  name, level, lang, composesFrom: string[], tags, score?
Gap:        pair: [string, string], frequency, suggestedName, suggestedLevel
Proposal:   id, name, level, composesFrom: [string, string], description, rationale, gap,
            status: 'draft' | 'submitted' | 'accepted' | 'rejected',
            createdAt, evaluationScore?, rejectionReason?
Council:    evaluate(proposal) -> Verdict
Verdict:    accepted: boolean, score: number, feedback?: string
Status:     registries, gaps, proposals, draft, submitted, accepted, rejected

Events:     'gap:detected', 'proposal:created', 'proposal:submitted',
            'proposal:accepted', 'proposal:rejected'
```

Names follow each language: `add_registry`, `submit_all`, `gap_threshold` in Python; `AddRegistry`, `SubmitAll`, `WithGapThreshold` in Go. In Go `Submit` and `SubmitAll` return an error where the others throw, a council returns `(Verdict, error)`, and `Proposals()` gives copies.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

17 theorems in `proofs/lean/Uncode/Level8.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `discoverer_gap_exact`: A gap is exactly a pair of two different names, the smaller first, that at least `th` primitives compose from, that no primitive composes from alone, and whose joined name no primitive has.
- `discoverer_gaps_ranked`: The gaps come most frequent first.
- `discoverer_covered_is_no_gap`: A pair that some primitive composes from, and from nothing else, is not a gap, however often the pair is seen.
- `discoverer_taken_name_is_no_gap`: A pair whose joined name a primitive already has is not a gap.
- `discoverer_level_is_above`: The suggested level is above every primitive that has one of the two names.
- `discoverer_level_of_unknown`: With no primitive of either name the suggested level is 1.
- `discoverer_propose_adds_drafts`: Proposing leaves every proposal there is as it was, and adds only drafts, for gaps.
- `discoverer_every_gap_proposed`: After proposing, every gap has a proposal.
- `discoverer_one_proposal_per_gap`: No gap gets two proposals, however often the discoverer proposes.
- `discoverer_submit_keeps_pairs`: Submitting never adds, removes or renames a proposal.
- `discoverer_submit_decides`: A draft that is submitted is accepted when the verdict is yes and rejected when it is no.
- `discoverer_decided_is_final`: A proposal that is not a draft is never changed by a submit: accepted and rejected are final, and a second submit of the same proposal does nothing.
- `discoverer_submit_touches_one`: A submit changes no proposal but the one it names.
- `discoverer_status_adds_up`: The status adds up: every proposal is a draft, accepted or rejected, exactly one of them.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-8/discoverer` |
| Python | `implementations/python/level-8/discoverer` |
| Go | `implementations/go/level-8/discoverer` |
| Rust | `implementations/rust/level-8/src/discoverer.rs` |
| lunna | `implementations/lunna/level-8/discoverer.lunna` |
| Reasoning pattern | `implementations/reasoning/level-8/discoverer` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/discoverer_diff.py`, 800 cases.

## Faults found

11 rows in `BUGS.md`: 4 failed the spec as it stood, 5 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 427, 441, 533 to 540, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- A confidence between 0 and 1 for each gap, a `confidenceThreshold`, and gaps marked low-confidence. The frequency and `gapThreshold` are what the code has.
- Evidence records on a gap, with a type and a source ecosystem.
- `maxProposals`. Proposals are bounded by the number of gaps.
- A generated SPEC.md and SCENARIOS.md for each proposal. A proposal carries a one-line description and rationale.
- proposals() sorted by status. They come oldest first.
- `analysis:complete` and `gap:updated` events, and an analyze() that returns counts.

## Spec

`specs/level-8/discoverer/SPEC.md`, `specs/level-8/discoverer/SCENARIOS.md`
