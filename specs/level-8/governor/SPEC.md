# SPEC: governor

## Purpose
Governance above the ecosystems. A governor keeps rules that primitives must respect, keeps the
conflicts between primitives, audits primitives against the rules that are active, and says what a
change to one primitive can break.

This file was rewritten on 7 Dec 2026 to say what the code does. Until then it described a governor
(govern, evolveRules with evidence, resolve with strategies, policies, stop) that none of the three
languages had. What follows has two parts: the part that is the same in Python, TypeScript and Go,
which is proved on a model in Lean and compared by a script, and what each language has of its own.

## Composed From (Level 7)
- `federation`: the ecosystems governed together

Nothing is imported: the governor stands alone in each language. It follows the patterns of
`federation` and `registry` (level 7), `council` and `evolver` (level 6) and `event-bus` (level 4).

## The common part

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

## What each language has of its own
None of this is proved or compared.

### Python
- `detect_cascades` answers a record: the changed primitive, the affected names, each with its
  distance (`distances`), a description, and an impact from the share of all primitive names that
  is affected: systemic above 0.3, spreading above 0.1, contained otherwise.
- `cascades()` gives the cascades detected so far.
- `GovernorConfig` had `auto_deprecate_on_cascade` and `conflict_resolution_strategy` until
  25 Dec 2026. Nothing read them, and they are gone.

### TypeScript
- Factories: `registerFactory(factory)` (the id must not be empty or already registered; announces
  `factory:registered`) and `removeFactory(id)` (true when it was there; announces `factory:removed`).
- Ecosystems: `addEcosystem({ id, name, list() })` (the id must not be empty or already added) and
  `removeEcosystem(id)`. The cascade and the checks below read the primitives of the ecosystems.
- Evaluation rules with weights: `addRule(rule)` (the id must not be empty or already there),
  `rules()`, and `evolveRules(outcomes)`. Each outcome names a rule and says success or failure;
  outcomes for unknown rules are skipped. A success adds one to the rule's successes and moves its
  weight toward its maximum by `learningRate` (default 0.1) of the distance left; a failure adds
  one to its failures and moves the weight toward its minimum the same way. Each announces
  `rule:evolved` {rule, oldWeight, newWeight}.
- Detected conflicts: `detectConflicts()` looks at every primitive name that two ecosystems have.
  A different level is a `level-assignment` conflict. A different composition, when both compose
  from something, is a `composition-overlap` conflict. Only conflicts not seen before are kept,
  announced (`conflict:detected`) and answered. `conflicts()` lists them; `resolveConflict`
  resolves them under the same rules as a registered conflict. The status counts them apart, as
  `conflicts` and `resolvedConflicts`.
- A structural audit, `audit()`: a primitive above level 0 that composes from nothing (warning); a
  score under 0.3 (error); a primitive that composes from itself (critical); a composition from a
  name no ecosystem has (warning); an ecosystem with no registered factory (info). The score
  starts at 1 and loses 0.01, 0.05, 0.15 or 0.3 for each finding by severity, never under 0, to
  two decimals. It announces `audit:complete` {report}. The last `maxAuditReports` (default 50)
  reports are kept, and the status gives the number kept as `audits`.
- `detectCascade` also gives each affected primitive's level and ecosystem, the source's level
  and `totalImpact`, the number affected.
- `destroy()` forgets everything, listeners included.

### Go
- Ecosystems: `AddEcosystem(eco)` (an ecosystem has `Name()` and `Primitives(ctx)`; nil or an empty
  name is an error; the same name replaces) and `RemoveEcosystem(name)`. They announce
  `ecosystem:added` and `ecosystem:removed`.
- Policies: `AddPolicy(policy)` (an empty name is an error; the same name replaces),
  `RemovePolicy(name)`, `Policies()`. They announce `policy:added` and `policy:removed`.
- A policy audit, `Audit(ctx)`: it fails when the context is cancelled, when there is no ecosystem,
  or when every ecosystem fails to give its primitives; an ecosystem that fails alone is left out.
  Each enabled policy is checked on each primitive: `min_score` (score under the threshold),
  `min_usage` (usage under the threshold), `max_level` (level above the threshold),
  `deprecate_old` (the primitive is deprecated). `require_tag` is a kind no check reads. The
  violations come most severe first. With `WithAutoEnforce(true)` one action is proposed for each
  primitive in violation, up to `WithMaxActions` (default 50): quarantine when the severity is
  above 2, deprecate otherwise. It announces `audit:started`, `action:generated` and
  `audit:completed`. `Audits()` gives the results; the status counts them as `TotalAudits`,
  `TotalViolations` and `TotalActions`.
- `Approve` and `Promote` answer an action and announce it (`action:approve`, `action:promote`).
  They keep nothing.
- `Cascade` reads the primitives of every ecosystem; an ecosystem that fails makes it fail.

## Rules proved
Proved in Lean (`governor_*` in `proofs/lean/Uncode/Level8.lean`) on small models. The code is
tested against these rules and compared with the definitions.

### The cascade (29 Nov 2026)
On a model of the graph: each primitive with what it composes from.
- **What a change reaches in at most k steps is exactly what a path of at most k steps reaches.**
- **A primitive is in the cascade exactly when it is not the changed one and a path of at most `cascadeDepth` steps reaches it;** its distance is the fewest steps.
- **The changed primitive is never in its own cascade,** even when the graph loops back to it.
- **A deeper look never loses what a shallower one found,** at the same distance.

### Rules, conflicts, audit and status (7 Dec 2026)
On a model of what a governor keeps: its rules (id, version, state, and whether a primitive breaks
the check), its conflicts (id, resolved or not) and a count of audits. Names, descriptions and
severities are not in the model.
- **A rule that is deprecated or superseded stays exactly as it is,** whatever is done afterwards.
- **No audit applies a rule that is deprecated or superseded:** no finding carries its id.
- **An audit finds a rule with a primitive exactly when** the primitive was given and an active rule with that id fails on it.
- **The checks that passed and the findings together are the primitives times the active rules.**
- **Evolving succeeds only on an active rule.** That rule stays, superseded, with its id and version; the new rule is last, active, with the next id and the version raised by one.
- **Adding makes one more rule and one more active rule. Evolving makes one more rule and leaves the number of active rules as it was. Deprecating leaves the number of rules as it was and makes one active rule fewer.**
- **Within one governor no two rules share an id,** and the ids follow the order of making.
- **Resolving a conflict is final:** once resolved, whatever is done afterwards, resolving it again is refused.
- **The counts add up:** active, deprecated and superseded rules are all the rules; resolved and unresolved conflicts are all the conflicts; the audits counted are the audits asked for.
- **Registering a conflict makes one more conflict and none more resolved. Resolving an open one makes one more resolved and no more conflicts.**
- **An operation that is refused changes nothing and announces nothing.** An audit announces itself once, then each finding once.

Not proved, because the model does not have them: what a name or a description must be, the four
severities, the text of a finding, that a rule handed out is a copy, and the times.

### The code against the definitions themselves
`scripts/governor_diff.py` runs the definitions, through Lean's interpreter (`proofs/lean/diff/GovernorDiff.lean`),
beside Python, TypeScript and Go. Each case has two halves. The first is a random graph (loops,
diamonds, primitives that compose from themselves, dependencies on names that are not primitives,
depths from 0 to 5 and a depth of -1) with changes to follow: every cascade, with its distances,
and the number of cascades counted must agree. The second is a new governor asked a random run of
operations, good and bad (blank names, checks that are not functions, rules and conflicts that do
not exist or are no longer active or unresolved, a conflict of a primitive with itself, checks that
fail to run or give no verdict): what every operation answered and announced, and every rule,
conflict and count at the end, must agree. An id is compared as the order of making. In the test
suite: 800 cases, all three agree, and on two more seeds. All 25 faults planted on 7 Dec 2026 were
caught on 300 cases. On 29 Nov 2026 the old TypeScript cascade agreed on 101 cases of 800 and the
old Go had none; all 12 faults planted then were caught.

## Choices made
29 Nov 2026: the affected primitives come by distance, then by name (as text); a name is one
primitive however many ecosystems have it; a cascade from a primitive that is not there is an error.

7 Dec 2026, where the earlier spec said nothing and the safest behaviour was taken:
- Only an active rule evolves or is deprecated.
- A rule handed out is a copy.
- A check must be a function when the rule is added or evolved, not when the audit first runs it.
- A conflict needs two different primitives, a description and a known severity, checked before
  anything is kept.
- Resolving a conflict is final and needs words.
- A check that fails to run, or gives no verdict, is a finding of severity error, and the audit goes on.
- A change that reaches nothing is not a cascade.
- A depth that is not a whole number of steps is the default.

## Fixed, each shown by a test that fails on the old code
29 Nov 2026:
- **Python: the depth was 10, not 3, and there were no distances.**
- **TypeScript: no depth at all, the changed primitive counted when a loop came back to it, and a primitive in two ecosystems counted twice.**
- **Go: no cascade check.**

7 Dec 2026:
- **TypeScript and Go had no governance rules, no registered conflicts and no rule audit.** Both now have them, beside what they had.
- **Python: a deprecated rule could be evolved back into an active one, and a superseded rule evolved twice left two active versions.**
- **Python: a superseded rule could be deprecated, and a rule could be deprecated twice.**
- **Python: the rules handed out were the governor's own,** so a caller could set a deprecated rule back to active.
- **Python: anything was taken as a check,** and the audit that met it failed.
- **Python: a conflict could be resolved again,** which replaced the first resolution.
- **Python: one primitive named twice was a conflict; a conflict needed no description and a resolution no words.** TypeScript's detected conflicts also took a resolution with no words.
- **Python: a severity that was not one of the four was stored, and then the call failed.**
- **Python: a check that raised, or answered something that was not a violation, stopped the audit,** which then reported nothing. A violation with an unknown severity was stored, and then the call failed.
- **Python: a change that reached nothing was kept, counted and announced as a cascade. Go counted and announced no cascade at all.**
- **A negative depth reached nothing in Python and TypeScript and gave 3 in Go; a depth of 1.5 failed in Python and was 1 in TypeScript.**
