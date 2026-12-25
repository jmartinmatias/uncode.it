# 081 · governor

Level 8 (Intelligence) · family: Reflection · introduced 2026-03-19

## What it is

Governance above the ecosystems. A governor keeps rules that primitives must respect, keeps the conflicts between primitives, audits primitives against the rules that are active, and says what a change to one primitive can break.

## Interface

### Names
| | Python | TypeScript | Go |
|---|---|---|---|
| make a governor | `Governor(config)` or `governor(config)` | `governor(config)` | `New(options...)` |
| cascade depth | `GovernorConfig.cascade_depth` | `cascadeDepth` | `WithCascadeDepth(n)` |
| add a rule | `add_rule(name, description, check_fn)` | `addGovernanceRule(name, description, check)` | `AddRule(name, description, check)` |
| evolve a rule | `evolve_rule(rule_id, new_check_fn, new_description?)` | `evolveRule(ruleId, check, description?)` | `EvolveRule(id, check, description)` |
| deprecate a rule | `deprecate_rule(rule_id)` | `deprecateRule(ruleId)` | `DeprecateRule(id)` |
| list the rules | `rules(active_only=False)` | `governanceRules(activeOnly?)` | `Rules(activeOnly)` |
| register a conflict | `register_conflict(primitives, description, severity?)` | `registerConflict(primitives, description, severity?)` | `RegisterConflict(primitives, description, severity)` |
| resolve a conflict | `resolve_conflict(conflict_id, resolution)` | `resolveConflict(conflictId, resolution)` | `ResolveConflict(id, resolution)` |
| list the conflicts | `conflicts(unresolved_only=False)` | `registeredConflicts(unresolvedOnly?)` | `Conflicts(unresolvedOnly)` |
| audit | `audit(primitives)` | `auditRules(primitives)` | `AuditRules(primitives)` |
| past audits | `audit_reports()` | `ruleAuditReports()` | `RuleAudits()` |
| cascade | `detect_cascades(primitives, name)` | `detectCascade(name)` | `Cascade(ctx, name)` |
| status | `status()` | `status()` | `Status()` |
| listen | `on(event, fn)` | `on(event, fn)` | `On(fn)` |

The names differ where a language already used the plain name for something of its own (in
TypeScript `addRule`, `rules`, `conflicts` and `audit`; in Go `Audit`). A refusal is an exception in
Python (`KeyError` when the rule or conflict does not exist, `ValueError` otherwise) and in
TypeScript (`Error`, with "not found" in its message when it does not exist), and an error in Go
(`ErrNotFound`, or `ErrRefused`, to be tested with `errors.Is`).

### Types
```
Rule:
  id: string                 "rule-0001", "rule-0002", ... counted for the whole process
  name: string
  description: string
  check: function            given a primitive, answers nothing or a violation
  status: 'active' | 'deprecated' | 'superseded'
  version: number            1 for a rule that was added
  createdAt, updatedAt       times

Violation (what a check answers when the primitive breaks the rule):
  description: string
  severity: 'info' | 'warning' | 'error' | 'critical'

Primitive (what a check is shown):
  name, level, lang, score, composes from, deprecated

Conflict:
  id: string                 "conflict-0001", ... counted for the whole process
  primitives: string[]
  description: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  resolution: string         absent until resolved
  resolved: boolean

Finding:
  rule id, primitive name, description, severity

Audit report:
  findings: Finding[]
  rules checked: number      the active rules
  primitives checked: number
  passed: number
  failed: number
  run at: time

Status:
  rules active, rules total, conflicts total, conflicts resolved, audits run, cascades detected
```
In Python a violation also carries a rule id, a rule name and a primitive name; the audit does not
read them. In Python the times are a monotonic clock, in TypeScript and Go the time of day.

### Rules
- Adding a rule needs a name that is not blank and a check that is a function; otherwise it is
  refused. The rule is active, at version 1, with a new id.
- Evolving a rule needs a rule that exists, is active, and a check that is a function. The rule
  becomes superseded. A new rule is made: a new id, the same name, the version raised by one,
  active, with the new check. An empty or absent description keeps the old one.
- Deprecating a rule needs a rule that exists and is active. It becomes deprecated.
- A rule that is deprecated or superseded never changes again. It cannot be evolved, deprecated
  or made active.
- The list of rules is in the order they were made. Every rule handed out is a copy: changing
  it changes nothing in the governor.
- Ids are counted for the whole process, not for one governor: two governors never share an id.
  They are four digits wide, and wider past 9999.

### Conflicts
- Registering a conflict needs at least two different primitive names, a description that is not
  blank, and a severity that is one of the four. The severity is medium when none is given.
  Otherwise it is refused and nothing is kept.
- Resolving a conflict needs a conflict that exists, is not resolved yet, and a resolution that is
  not blank. Resolving is final: a second resolution is refused and the first one stays.
- The list of conflicts is in the order they were made.

### Audit
- An audit runs every active rule on every primitive it is given: primitive by primitive, and for
  each primitive rule by rule in the order the rules were made. Rules that are deprecated or
  superseded are not run.
- A check that answers nothing has passed. A check that answers a violation gives a finding with
  the rule's id, the primitive's name, and the violation's description and severity.
- A check that raises, throws or panics has not passed: it gives a finding of severity error whose
  description starts with "the check failed". A check that answers anything else (not a violation,
  or a violation whose severity is not one of the four) gives a finding of severity error with the
  description "the check gave no verdict". The audit goes on with the next check.
- passed counts the checks that passed, failed the findings. Together they are the primitives times
  the active rules.
- Every report is kept, with no limit, and counted in the status.

### Cascade
- A change to a primitive can break those that compose from it, then those that compose from them,
  and so on. The cascade is every primitive so reached in 1 to `cascadeDepth` steps (default 3),
  other than the changed one, each once with the fewest steps it takes, by distance then by name
  (as text).
- A name is one primitive however many ecosystems have it. A cascade from a name that is not a
  primitive is an error.
- A depth that is not a whole number of steps, 0 or more, is taken as the default 3.
- A change that reaches at least one primitive is a cascade: it is counted in the status and
  announced. A change that reaches nothing is neither.
- How likely a change is to break a dependent is not defined and not computed.

### Status
- rules active counts the active rules; rules total every rule made. Active, deprecated and
  superseded together are the total.
- conflicts total counts the registered conflicts, conflicts resolved those resolved.
- audits run counts the audits; cascades detected the changes that reached something.

### Events
| what happened | Python | TypeScript | Go (`Event.Type`) |
|---|---|---|---|
| a rule was added | `rule:added` {id, name} | `rule:added` {id, name} | `rule:added` |
| a rule evolved | `rule:evolved` {old_id, new_id, version} | `rule:superseded` {oldId, newId, version} | `rule:evolved` |
| a rule was deprecated | `rule:deprecated` {id, name} | `rule:deprecated` {id, name} | `rule:deprecated` |
| a conflict was registered | `conflict:registered` {id, primitives, severity} | `conflict:registered` {id, primitives, severity} | `conflict:registered` |
| a conflict was resolved | `conflict:resolved` {id, resolution} | `conflict:resolved` {conflict} | `conflict:resolved` |
| an audit ended | `audit:completed` {findings, passed, failed} | `audit:completed` {findings, passed, failed} | `audit:completed` |
| one finding of that audit | `audit:finding` {rule_id, primitive, severity} | `audit:finding` {ruleId, primitive, severity} | `audit:finding` |
| a cascade | `cascade:detected` {root, affected_count, impact} | `cascade:detected` {breakage} | `cascade:detected` |

- An operation that is refused announces nothing and changes nothing.
- An audit announces that it ended first, then each finding in the order of the report.
- A listener that fails does not stop the others or the operation.
- In Python and TypeScript `on(event, fn)` listens to one event and returns its unsubscribe;
  unsubscribing twice changes nothing more. In Go `On(fn)` hears every event, as an `Event` with a
  type, a message in words and a time, and returns its unsubscribe.
- In TypeScript the event is `rule:superseded` because `rule:evolved` was already the event of the
  weights (below). In Go the rule audit and the policy audit (below) both announce
  `audit:completed`; the message tells them apart.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

39 theorems in `proofs/lean/Uncode/Level8.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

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
- `gv_run_conflict_ids`: Whatever a governor is asked, the ids of its conflicts stay 1, 2, 3 and so on in the order they were registered: no two conflicts share an id.
- `governor_status_conflicts_add_up`: The resolved conflicts and the unresolved ones together are all the conflicts, registering one makes one more conflict and none more resolved, and resolving an open one makes one more resolved and no more conflicts.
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

16 rows in `BUGS.md`: 3 failed the spec as it stood, 10 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 401 to 403, 426, 440, 541 to 550, 833.

## Limits and open points

- Still open: Governor: each language keeps a part of its own beside the common one (TypeScript: factories, weights, detected conflicts, structural audit; Go: policies and actions; Python: impact). Those parts are described in the spec and neither proved nor compared.
- Still open: Governor, seen and left: TypeScript's `status().audits` stops at 50; Go's `PolicyRequireTag` is checked by nothing and `Approve` and `Promote` keep nothing; Python's `auto_deprecate_on_cascade` and `conflict_resolution_strategy` are read by nothing; rule audit reports are kept without limit.

## Spec

`specs/level-8/governor/SPEC.md`, `specs/level-8/governor/SCENARIOS.md`
