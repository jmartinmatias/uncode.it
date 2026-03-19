# SCENARIOS: discoverer
# HOLDOUT

## S1: Analyze registry and find gaps
- const disc = createDiscoverer({ registry: reg }); const result = disc.analyze(); result.scannedPrimitives > 0; result.gapsFound >= 0

## S2: Analyze with no registry throws
- const disc = createDiscoverer({}); disc.analyze() throws error about missing registry

## S3: Analyze with explicit registry parameter
- const disc = createDiscoverer({}); disc.analyze(otherRegistry); does not throw; uses otherRegistry

## S4: Gaps sorted by confidence descending
- Analyze a registry with two gap-producing compositions. disc.gaps()[0].confidence >= disc.gaps()[1].confidence

## S5: Gap id is deterministic
- Analyze registry where "pipeline" + "store" compose frequently. const id1 = disc.gaps().find(g => g.suggestedName includes "pipeline").id; analyze again; same id appears

## S6: Re-analyze merges evidence rather than duplicating
- disc.analyze(); const count1 = disc.gaps().length; disc.analyze(); disc.gaps().length === count1 (not doubled)

## S7: Gaps below confidence threshold still stored
- createDiscoverer({ confidenceThreshold: 0.9 }); analyze registry with a weak pattern (confidence 0.5). disc.gaps() includes it, but confidence < 0.9

## S8: Propose generates spec content
- Detect a high-confidence gap. const p = disc.propose(gap); p.specContent includes "# SPEC:"; p.scenariosContent includes "# SCENARIOS:"

## S9: Propose on low-confidence gap throws
- createDiscoverer({ confidenceThreshold: 0.8 }); detect gap with confidence 0.5. disc.propose(gap) throws error about confidence

## S10: Propose at max proposals limit throws
- createDiscoverer({ maxProposals: 1 }); propose one gap successfully. disc.propose(secondGap) throws "max proposals"

## S11: Proposal status starts as draft
- const p = disc.propose(gap); p.status === 'draft'

## S12: Proposals sorted by status then createdAt
- Create two proposals, submit one. disc.proposals()[0].status === 'draft' (draft before submitted)

## S13: Submit proposal to council - accepted
- Propose a gap. Mock council to return score 0.8. const r = await disc.submit(proposal, council); r.accepted === true; r.proposal.status === 'accepted'

## S14: Submit proposal to council - rejected
- Propose a gap. Mock council to return score 0.4. const r = await disc.submit(proposal, council); r.accepted === false; r.proposal.status === 'rejected'

## S15: Submit non-draft proposal throws
- Propose and submit (accepted). disc.submit(sameProposal, council) throws about resubmission

## S16: gap:detected event fires
- let events = []; disc.on("gap:detected", e => events.push(e)); disc.analyze(); events.length >= 1 for each new gap

## S17: proposal:created event fires
- let events = []; disc.on("proposal:created", e => events.push(e)); disc.propose(gap); events.length === 1

## S18: proposal:accepted event fires on accept
- disc.on("proposal:accepted", handler); submit proposal that council accepts. handler called once

## S19: proposal:rejected event fires on reject
- disc.on("proposal:rejected", handler); submit proposal that council rejects. handler called once

## S20: destroy clears all state
- disc.analyze(); disc.propose(gap); disc.destroy(); disc.gaps().length === 0; disc.proposals().length === 0
