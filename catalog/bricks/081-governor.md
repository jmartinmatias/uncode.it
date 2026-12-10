# 081 · governor

Level 8 (Intelligence) · family: Reflection · introduced 2026-03-19

## What it is

Governance above the ecosystems. A governor keeps rules that primitives must respect, keeps the conflicts between primitives, audits primitives against the rules that are active, and says what a change to one primitive can break.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

37 theorems in `proofs/lean/Uncode/Level8.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `governor_seen_exact`: What a change reaches in at most `k` steps is exactly what some path of at most `k` steps reaches.
- `governor_cascade_exact`: A primitive is in the cascade exactly when it is not the changed one and a path of at most `depth` steps reaches it; its distance is the fewest steps of any such path.
- `governor_root_not_affected`: The changed primitive is never in its own cascade, even when the graph loops back to it.
- `governor_cascade_monotone`: A deeper look never loses what a shallower one found, and finds it at the same distance.
- `governor_inactive_for_good`: A rule that is deprecated or superseded is there for good, exactly as it is: whatever is done afterwards, the same rule, unchanged, is still among the rules.
- `governor_audit_exact`: An audit finds a rule with a primitive exactly when the primitive is one it was given and an active rule with that id fails on it.
- `governor_audit_counts`: In an audit every active rule is checked on every primitive: the checks that passed and the findings together are the primitives times the active rules.
- `governor_ids_in_order`: Whatever a new governor is asked, the ids of its rules are 1, 2, 3 and so on in the order the rules were made: no two rules share an id.
- `governor_inactive_never_applied`: A rule that is deprecated or superseded is not applied by an audit: no finding carries its id.
- `governor_evolve_next_version`: Evolving succeeds only on an active rule.
- `governor_add_counts`: Adding a rule makes one more rule and one more active rule.
- `governor_evolve_counts`: Evolving a rule makes one more rule and leaves the number of active rules as it was: one version takes the place of the other.
- `governor_deprecate_counts`: Deprecating a rule leaves the number of rules as it was and makes one active rule fewer.
- `governor_status_rules_add_up`: The counts of a status add up: every rule is active, deprecated or superseded, and only one of the three.
- `governor_status_conflicts_add_up`: The resolved conflicts and the unresolved ones together are all the conflicts.
- `governor_audits_counted`: The audits a status counts are the audits that were asked for: nothing else changes the count.
- `governor_resolve_final`: Resolving a conflict is final: once it has been resolved, whatever is done afterwards, resolving it again is refused.
- `governor_refused_changes_nothing`: An operation that is refused changes nothing.
- `governor_refused_is_silent`: An operation that is refused announces nothing.
- `governor_audit_announces`: An audit announces itself once, then each of its findings once.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-8/governor` |
| Python | `implementations/python/level-8/governor` |
| Go | `implementations/go/level-8/governor` |
| Rust | `implementations/rust/level-8/src/governor.rs` |
| lunna | `implementations/lunna/level-8/governor.lunna` |
| Reasoning pattern | `implementations/reasoning/level-8/governor` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/governor_diff.py`, 800 cases.

## Faults found

15 rows in `BUGS.md`: 3 failed the spec as it stood, 9 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 401 to 403, 426, 440, 541 to 550.

## Limits and open points

- Still open: Governor: each language keeps a part of its own beside the common one (TypeScript: factories, weights, detected conflicts, structural audit; Go: policies and actions; Python: impact). Those parts are described in the spec and neither proved nor compared.
- Still open: Governor, seen and left: TypeScript's `status().audits` stops at 50; Go's `PolicyRequireTag` is checked by nothing and `Approve` and `Promote` keep nothing; Python's `auto_deprecate_on_cascade` and `conflict_resolution_strategy` are read by nothing; rule audit reports are kept without limit.

## Spec

`specs/level-8/governor/SPEC.md`, `specs/level-8/governor/SCENARIOS.md`
