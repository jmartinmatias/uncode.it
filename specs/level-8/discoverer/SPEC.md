# SPEC: discoverer

## Purpose
Finds primitives that are missing. A gap is two primitives that are often composed together while no primitive is dedicated to the pair. The discoverer finds the gaps in the registries it is given, makes one proposal for each gap, and has a council decide each proposal.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name, and this file described a fourth. The TypeScript design was the nearest to this file's purpose and to the reasoning pattern, so it is now the design in every language. What the earlier file asked for and is not here is listed at the end.

## Composed From (Level 7)
- `registry`: where the primitives and their compositions come from

## Composed From (Level 6)
- `council`: who decides a proposal

## Composed From (Level 8)
- `observer`: a gap is one of the observer's patterns, with two more conditions

## Interface (pseudocode)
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

## Behavior

### Registries
- addRegistry refuses a registry whose id is empty or already there.
- removeRegistry is true exactly when a registry of that id was there.
- The primitives looked at are those of every registry, in the order the registries were added, as each registry lists them at the moment of the scan.

### Gaps
- A pair is two different names, the smaller first (names compared as text). A primitive composes from a pair when both names are in its `composesFrom`. A name listed twice counts once.
- The frequency of a pair is the number of primitives that compose from it.
- A pair is covered when some primitive composes from the two and from nothing else.
- The joined name of a pair is `a-b`.
- A gap is exactly a pair whose frequency is at least `gapThreshold`, that is not covered, and whose joined name no primitive has.
- The gaps come most frequent first, and those of the same frequency in the order of their names.
- `suggestedName` is the joined name. `suggestedLevel` is one above the highest level of any primitive that has one of the two names, and 1 when no primitive has either.
- A `gapThreshold` that is not a whole number of 1 or more counts as 1.
- scan() looks at the registries as they are now. After it, gaps() is the gaps of that moment: a gap that a new primitive covers is a gap no more, and a frequency follows the registries.
- scan() returns the gaps this discoverer had never found before, and emits `gap:detected` for each of those. A gap that goes and comes back is not told of twice.

### Proposals
- propose() scans, then makes a proposal for each gap that has none, in the order of the gaps. It returns the new ones and emits `proposal:created` for each, once all are in place.
- A gap gets one proposal for the life of the discoverer, whatever became of that proposal. A rejected gap is not proposed again.
- A new proposal is a draft. Its id is `proposal-N`, N counting from 1 in each discoverer. Its name and level are the gap's suggestions, and it composes from the pair.
- proposals() gives every proposal, oldest first.

### The council
- submit(id, council?) asks a council to decide: the one given to the call, else the one of the config.
- submit refuses, and changes nothing, when there is no proposal of that id, when the proposal is not a draft, or when there is no council. With no council nothing is ever accepted.
- The proposal is `submitted` while the council is asked, and `proposal:submitted` is emitted.
- The proposal is accepted exactly when the verdict says accepted and its score is a number, not NaN or infinite, of at least `acceptanceThreshold`. Otherwise it is rejected. The matching event is emitted.
- The score, when it is such a number, is kept as `evaluationScore`.
- The rejection reason is the council's feedback when it gave some; else "Rejected by the council", "No score given", or "Score S below threshold T", whichever is the case.
- A council that throws (in Go: returns an error or panics), or whose answer is not a verdict (a promise or coroutine counts as no verdict), has decided nothing: the proposal is a draft again, the error reaches the caller, and the proposal can be submitted again.
- Accepted and rejected are final: no call of the discoverer changes a decided proposal.
- submitAll submits every draft, oldest first, and stops at the first that fails.

### Status, events, destroy
- status() counts the registries, the gaps of the last scan, and the proposals by status. draft + submitted + accepted + rejected = proposals.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the registries, gaps, proposals and listeners.

### Limits
- In TypeScript and Python the proposals handed out are the discoverer's own objects, so a caller that writes to one changes it. "Final" above is about what the discoverer does. Go hands out copies.
- Names are ordered as each language orders text. The three agree on every name made of characters below U+10000; above that TypeScript orders by UTF-16 unit.
- The council is asked synchronously.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level8.lean`, section `discoverer`), where names are numbers and the joined name is any function of the two. The code is tested against these rules and compared with the Lean definitions on random registries by `scripts/discoverer_diff.py`; it is not proved.

- `discoverer_gap_exact`: a gap is exactly a pair of two different names, the smaller first, that at least the threshold of primitives compose from, that no primitive composes from alone, and whose joined name no primitive has.
- `discoverer_gaps_ranked`: the gaps come most frequent first.
- `discoverer_covered_is_no_gap`, `discoverer_taken_name_is_no_gap`: the two exclusions, however often the pair is seen.
- `discoverer_level_is_above`, `discoverer_level_of_unknown`: the suggested level is above every primitive of either name, and 1 when there is none.
- `discoverer_propose_adds_drafts`: proposing leaves every proposal as it was and adds only drafts, for gaps.
- `discoverer_every_gap_proposed`, `discoverer_one_proposal_per_gap`: after proposing every gap has a proposal, and none has two, however often the discoverer proposes.
- `discoverer_submit_decides`: a draft that is submitted is accepted when the verdict is yes and rejected when it is no.
- `discoverer_decided_is_final`: a proposal that is not a draft is never changed by a submit.
- `discoverer_submit_touches_one`, `discoverer_submit_keeps_pairs`: a submit changes no other proposal, and adds, removes or renames none.
- `discoverer_status_adds_up`: every proposal is a draft, accepted or rejected, exactly one of them.

Not in the model: the registries being added and removed (the comparison covers it), events, the score and its threshold (the model takes the verdict as yes or no), the `submitted` moment, and time.

## Asked for by the earlier file and not here
- A confidence between 0 and 1 for each gap, a `confidenceThreshold`, and gaps marked low-confidence. The frequency and `gapThreshold` are what the code has.
- Evidence records on a gap, with a type and a source ecosystem.
- `maxProposals`. Proposals are bounded by the number of gaps.
- A generated SPEC.md and SCENARIOS.md for each proposal. A proposal carries a one-line description and rationale.
- proposals() sorted by status. They come oldest first.
- `analysis:complete` and `gap:updated` events, and an analyze() that returns counts.
