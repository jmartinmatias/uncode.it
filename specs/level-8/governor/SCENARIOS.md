# SCENARIOS: governor
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. The 25 scenarios before that day were about a governor
(govern, evolveRules with evidence, resolve with strategies, policies, stop) that no language had.
These are about the common part, with Python's names; the spec gives the names in TypeScript and Go.
`ok` is a check that answers nothing, `fails` a check that answers a violation of severity warning.

## S1: A new governor is empty
- g = governor(); g.status() has rules_active 0, rules_total 0, conflicts_total 0, conflicts_resolved 0, audits_run 0, cascades_detected 0

## S2: Adding a rule
- r = g.add_rule("quality", "score at least 3", ok); r.status is active; r.version is 1; g.status().rules_active is 1

## S3: A rule needs a name
- g.add_rule("", "d", ok) is refused; g.add_rule("   ", "d", ok) is refused; g.status().rules_total is 0

## S4: A rule needs a check that is a function
- g.add_rule("a", "d", 5) is refused; g.status().rules_total is 0

## S5: Evolving a rule
- a = g.add_rule("a", "first", ok); b = g.evolve_rule(a.id, ok); b.id differs from a.id; b.version is 2; b.name is "a"; b.description is "first"; g.rules() gives a superseded, then b active

## S6: Evolving twice
- c = g.evolve_rule(b.id, ok, "third"); c.version is 3; c.description is "third"; g.status().rules_total is 3; g.status().rules_active is 1

## S7: A superseded rule does not evolve
- After S5, g.evolve_rule(a.id, ok) is refused; g.status().rules_total stays 2

## S8: Deprecating a rule
- r = g.add_rule("a", "d", ok); g.deprecate_rule(r.id).status is deprecated; g.status().rules_active is 0; g.status().rules_total is 1

## S9: A deprecated rule is never active again
- After S8, g.evolve_rule(r.id, ok) is refused; g.deprecate_rule(r.id) is refused; g.rules()[0].status is deprecated

## S10: A rule handed out is a copy
- After S8, set the status of r, or of g.rules()[0], to active; g.status().rules_active is still 0

## S11: An unknown rule
- g.evolve_rule("nope", ok) and g.deprecate_rule("nope") are refused as not found

## S12: Registering a conflict
- c = g.register_conflict(["pipe", "compose"], "overlap"); c.resolved is false; c.severity is medium; g.status().conflicts_total is 1

## S13: A conflict needs two different primitives
- g.register_conflict(["solo"], "d") is refused; g.register_conflict(["a", "a"], "d") is refused; g.status().conflicts_total is 0

## S14: A conflict needs a description and a known severity
- g.register_conflict(["a", "b"], "") is refused; g.register_conflict(["a", "b"], "d", "bogus") is refused; g.status().conflicts_total is 0

## S15: Resolving a conflict
- c = g.register_conflict(["a", "b"], "d"); r = g.resolve_conflict(c.id, "merged into a"); r.resolved is true; r.resolution is "merged into a"; g.status().conflicts_resolved is 1

## S16: Resolving is final
- After S15, g.resolve_conflict(c.id, "something else") is refused; g.conflicts()[0].resolution is still "merged into a"

## S17: A resolution needs words, and an unknown conflict is not found
- g.resolve_conflict(c.id, "  ") on an unresolved conflict is refused and it stays unresolved; g.resolve_conflict("nope", "x") is refused as not found

## S18: An audit finds what breaks an active rule
- g.add_rule("quality", "d", a check that fails under score 3); report = g.audit([good with score 4, bad with score 1.5]); report.findings has one finding, for bad; report.passed is 1; report.failed is 1

## S19: An audit skips rules that are not active
- a, b, c are three rules that fail on everything; evolve b to ok; deprecate a; g.audit([p]) has one finding, with c's id; report.rules_checked is 2

## S20: The counts of an audit add up
- With 2 active rules and 3 primitives, report.passed + report.failed is 6 and report.failed is the number of findings

## S21: A check that fails to run is a finding
- g.add_rule("boom", "d", a check that raises); g.add_rule("fine", "d", ok); report = g.audit([p, q]); two findings of severity error, both with boom's id; report.passed is 2; g.status().audits_run is 1

## S22: A check that gives no verdict is a finding
- g.add_rule("yes", "d", a check that answers true); g.audit([p]) has one finding of severity error with the description "the check gave no verdict"

## S23: Events
- Listen to rule:added, rule:evolved, rule:deprecated, conflict:registered, conflict:resolved; add, evolve, deprecate the new rule, register, resolve: each is heard once, in that order
- Listen to audit:completed and audit:finding; an audit with two findings is heard as audit:completed, audit:finding, audit:finding

## S24: A refused operation announces nothing
- Listen to every event; deprecate a deprecated rule, resolve a resolved conflict, register a conflict of one primitive: nothing is heard and the status is as before

## S25: Unsubscribing
- unsub = g.on("rule:added", handler); g.add_rule(...); unsub(); unsub(); g.add_rule(...); handler was called once
- A listener that raises does not stop the next listener or the operation

## S26: A cascade follows what composes from the changed primitive
- With p0, p1 from p0, p2 from p1, up to p5: g.detect_cascades(prims, "p0") gives p1 at 1, p2 at 2, p3 at 3 and nothing further, with the default depth of 3

## S27: The changed primitive is not in its own cascade
- With a from b and b from a: the cascade of a is b at 1, and nothing else

## S28: A change that reaches nothing is not a cascade
- With a, and b from a: the cascade of b is empty; g.status().cascades_detected is 0; cascade:detected is not heard. The cascade of a has b; cascades_detected is 1; cascade:detected is heard once

## S29: An unknown primitive
- g.detect_cascades(prims, "nope") is an error

## S30: A depth that is not a whole number of steps
- A governor made with a cascade depth of -1 follows a change 3 steps, as the default does

## S31: Status counts add up
- After any run of operations: the active, deprecated and superseded rules of g.rules() together are g.status().rules_total; the unresolved conflicts plus conflicts_resolved are conflicts_total
