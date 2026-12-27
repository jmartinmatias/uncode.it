# 094 · gate

Level 3 (Components) · family: Audit trail · introduced 2026-11-22

## What it is

An action runs only when its rule allows it. A rule may demand an approval from someone other than the requester ("four eyes"). Every request, approval, denial and completion is a level 2 record, so the log alone shows that each action was allowed when it ran.

## Interface

```
request(rules, log, who, what, rule, when, data?, sig?) → log  (the request's id is the head of this log)
checked(rules, log, who, id, when, passed, evidence?) → log  (who ran the request's check, and whether it passed)
approve(rules, log, who, id, when, sig?, until?)   → log    (until: the last time the approval is good; without it, it has no end)
deny(rules, log, who, id, when, sig?)              → log    (also takes back an approval, until the action starts)
start(rules, log, id, when)                        → log    (the requester is about to act on the outside world)
done(rules, log, id, when, result?)                → log    (the requester carried the action out)
fail(rules, log, id, when, reason)                 → log    (a started action did not complete, or its outcome is unknown)
status(rules, log, id)                             → "allowed" | "waiting" | "denied" | "started" | "done" | "failed" | "unknown"
approvals(rules, log, id)                          → list of who has approved so far
requests(rules, log, at?)                          → every request, oldest first: { id, who, what, rule, when, data, status, approvals, checked, stamp?, until? }
                                                     as they stand at the last record, or at the time `at`
audit(rules, log)                                  → { ok, at, reason }

Where:
  rules: { <rule id>: { approval: boolean, approvers: list of who } }
         approvers empty: anyone other than the requester may approve
         check (optional): true when someone other than the requester must record a passing check first
         checkers (optional): who may check; empty: anyone other than the requester
         needs (optional): how many different people must approve; 1 when absent
         keys (optional): { who: public key }. When given, an approval or denial counts only if it is
         signed by an approver whose key is listed
         askers (optional): { who: public key }. When given, only the people listed may ask under
         the rule, and a request counts only if it is signed by its asker for its place in the log
         stamped (optional): true when every request under the rule must carry the stamp of the rule
         log (optional): the name of the one log the rule is for; only with stamped: true
  log:   a level 2 record log
  The records written carry, in detail:
    { kind: "request", data, stamp?, sig? }   { kind: "approval", ref: id, until?, sig? }   { kind: "denial", ref: id, sig? }
    { kind: "check", ref: id, passed, evidence }
    { kind: "start", ref: id }   { kind: "done", ref: id, result? }   { kind: "failure", ref: id, reason }
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [chain](091-chain.md) (level 1), [signature](092-signature.md) (level 1), [record](093-record.md) (level 2).

## Used by

[keeper](095-keeper.md) (level 4), [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

76 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `gate_step_keeps_rule`: A step never changes who asked, what the rule demands, or who may approve.
- `gate_past_needs_approval`: The point of the gate.
- `gate_done_needs_approval`: The same, read for a finished action.
- `gate_start_needs_approval`: And for one that has only begun: nothing touches the outside world before the approvals are in.
- `gate_two_approvers`: With "two approvers": when a request is done, there are two different people other than the requester who are permitted to approve.
- `gate_no_self_approval`: Nobody approves their own request.
- `gate_deny_requester_refused`: Nobody denies their own request.
- `gate_no_unpermitted_approval`: Someone who is not permitted cannot approve.
- `gate_no_unpermitted_denial`: Someone who is not permitted cannot deny.
- `gate_only_requester_starts`: Only the requester can start the action.
- `gate_no_double_approval`: The same person cannot approve twice.
- `gate_waiting_cannot_run`: A waiting request cannot be marked done.
- `gate_final`: Denied, done and failed are final: nothing is accepted after them.
- `gate_past_stays`: Once an action has started, every later event leaves it started, done or failed, and none of them is another start.
- `gate_starts_at_most_once`: Whatever events arrive, in whatever order, an accepted history holds at most one start: the gate never lets the same action touch the outside world twice.
- `gate_free_rule_runs`: A rule that needs no approval: the requester can run it at once.
- `gate_two_approvals_allow`: The gate is not a wall: two different permitted approvers, neither of them the requester, open a request that needs two approvals.
- `gate_open_needs_check`: Whatever events arrive, in whatever order: under a rule that wants a check, a request that is allowed, started, done or failed has a passing check behind it, made by someone other than the requester who was permitted to check.
- `gate_no_self_check`: Nobody checks their own request.
- `gate_passing_check_opens`: A rule that wants only a check: one passing check, by a permitted person other than the requester, opens the request.
- `gate_no_approval_unchecked`: Under a rule that wants a check, no approval counts before a check has passed.
- `gate_state_is_pinned_by_the_head`: Two logs with the same head replay to the same gate state: the head pins down what the gate decided.
- `gate_presented_log_is_the_true_log`: A chain of links that verifies and ends in the pinned head is the true log, link for link: nobody can present a different history for that head.
- `gate_done_on_a_pinned_log_was_approved`: The trust column in one statement.
- `gate_a_cut_log_has_another_head`: Cutting the newest events off a log changes its head (unless nothing was cut): with the head pinned, a shortened log is noticed.
- `gate_approvers_are_in_the_events`: Every approver of a request that started with none appears in the events as an approval: the gate invents no approver.
- `gate_every_approver_signed`: Every approver of a request the log was accepted for really signed their approval.
- `gate_done_was_approved_and_signed`: The trust column with signatures: a signed log that replays to "done" under a rule asking for `need` approvals shows at least `need` different people, none the requester, each permitted, and each of them signed their own approval.
- `gate_a_wrong_signature_spoils_the_log`: A signature made by someone else does not count: if the key under which an approval checks out is not the named approver's, the log is not well signed for that entry, whatever else is in it.
- `gate_on_a_record_log`: In a log kept by the record brick nothing is dated after its newest entry; and when the gate, replaying that log oldest first, shows the action as done, the approvals were there.
- `gate_keyed_step_is_a_step`: Comparing keys only ever refuses more: what the keyed gate accepts, the gate accepts, with the same result.
- `gate_keyed_run_is_a_run`: The same for a whole history.
- `gate_no_self_approval_by_key`: Nobody approves their own request under a second name: an approval from whoever holds the asker's key is refused.
- `gate_no_second_approval_by_key`: Nobody approves twice under a second name: an approval made with a key that has approved already is refused.
- `gate_no_self_decision_by_key`: Nor do they deny or check it under a second name.
- `gate_keyed_step_keeps_other_keys`: One keyed step keeps this true: every approver holds a key that is not the asker's.
- `gate_keyed_approvers_hold_another_key`: Whatever events arrive, in whatever order: every approver of a request the keyed gate has handled holds a key that is not the asker's.
- `gate_keyed_step_keeps_keys_different`: One keyed step keeps this true: the keys of the approvers are all different.
- `gate_keyed_approvers_hold_different_keys`: Whatever events arrive, in whatever order: the approvers of a request the keyed gate has handled hold keys that are all different.
- `gate_request_was_signed_by_its_asker`: A request the gate took was signed by its asker, for the place it stands at.
- `gate_a_request_is_signed_for_one_place`: A signature made for one place opens no other.
- `gate_done_was_asked_and_approved_under_different_keys`: The trust column with keys on both sides.
- `gate_stamped_request_matches_its_rule`: A request the gate took carries the stamp of the rule it is judged by, and is opened as that rule says.
- `gate_wrong_stamp_is_refused`: A request stamped for another rule is refused.
- `gate_wrong_stamp_refuses_the_log`: And nothing that follows it is taken either: the whole log is refused.
- `gate_one_stamp_one_rule`: One stamp, one rule: if two rules both take the same stamped request, they are the same rule.
- `gate_stamped_log_has_one_verdict`: Two checkers that both accept a stamped log reach the same verdict, whatever rules each was handed: they were handed the same rule.
- `gate_stamped_log_is_refused_under_another_rule`: A log accepted under one rule is refused under every other: handing the checker a changed rule does not go unseen.
- `gate_named_log_is_refused_under_another_name`: A log accepted under a rule that names one log is refused, whole, under the same rule naming another.
- `gate_a_request_in_a_log_goes_its_own_way`: Each request in a log goes its own way: where a request stands after a whole log is where it stands after its own events alone, from the record that asked for it, whatever stands between them.
- `gate_the_checker_is_in_the_events`: The last passing check of a request that had none is in its events.
- `gate_in_a_whole_log_nothing_runs_unearned`: The gate's promise for a whole log.
- `gate_a_whole_pinned_log_shows_only_what_was_earned`: The same for whoever holds the head.
- `gate_an_id_names_one_request`: An id names one request: two records of a log that ask have the same seal only when they stand at the same place.
- `gate_lapse_keeps_what_holds`: Taking out approvals keeps all of that.
- `gate_held_step_keeps_what_holds`: And so does an accepted record, when `P` or `C` holds of what it says.
- `gate_what_counts_is_good`: An approval that counts at a time, on a request that has not started, is good at that time.
- `gate_open_holds`: A fresh request, before any record about it.
- `gate_a_start_rests_on_approvals_that_are_good`: When a start is recorded at time `t`, the approvals it rests on are good at `t`.
- `gate_a_no_takes_back_a_yes`: A no takes a yes back: someone who may approve can deny a request that is already allowed.
- `gate_held_past_stays`: What has started stays started, whatever comes to an end later, and does not start again.
- `gate_held_begins`: Only the asker's own start or done begins an action, on a request that is allowed at that time.
- `gate_held_acts`: A record of a start, of its end or of its failure is the asker's, and leaves the request started or ended.
- `gate_after_a_no_nothing_runs`: And after a no nothing happens to the request, whenever it comes.
- `gate_a_yes_counts_up_to_its_end`: Up to the end of each approval, and at it, a request stands as it stood: nothing lapses too early.
- `gate_without_ends_nothing_lapses`: Where no approval has an end, this is the step the theorems above are about.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/gate` |
| Python | `implementations/python/level-3/gate` |
| Go | `implementations/go/level-3/gate` |
| Rust | `implementations/rust/level-3/src/gate.rs` |
| lunna | `implementations/lunna/level-3/gate.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/gate` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/gate_diff.py`, 3000 cases; `scripts/gate_diff.py --keys`, 600 cases.

## Faults found

23 rows in `BUGS.md`: 6 failed the spec as it stood, 10 were choices where the spec was silent, 1 were missing parts, 6 were wrong statements in the spec. Rows 513 to 514, 677, 681, 687, 689 to 690, 692, 695, 699, 701, 704 to 708, 739 to 740, 766, 863 to 864, 873 to 874.

## Limits and open points

**What it does not do**

- **It does not run the action.** `start`, `done` and `fail` record what the requester says. The
  caller must call the gate before acting; nolo does that for every tool and effect.
- **At most once, not exactly once.** After a crash between `start` and the outcome the gate cannot
  know whether the action happened. It guarantees no second attempt, not that the first one landed.
- **Without keys, it does not prove who approved.** "person:ana" is then a claim in a record. List
  keys on the rule to require signatures. With keys, the proof is as good as the secrecy of ana's
  key and the protection of the place where her public key is listed.
- **It does not version the rules, unless a rule is `stamped`.** The rules are an input. Under a
  stamped rule every request names the rule it was asked under, and a checker handed another is
  refused ("A request names its rule", above). Under any other rule, keep the rules where the
  log's keeper cannot change them. A change of rules inside a log is not built.
- **An end is as good as the clock of whoever writes the log** (27 Dec 2026). The time of a start is not signed.
  Whoever holds the log can write a start with an earlier time, down to the time of the record before
  it, and an approval that has just run out then still counts. A clock put forward ends approvals early.
- **A log with an `until` in it is refused by a gate or a checker of before 27 Dec 2026** when the approval
  is signed ("bad signature"). When it is not, such a program does not know the end and takes the approval
  as good for ever.
- **A check is only as good as its command.** The gate records who ran it, what they saw and
  whether it passed. It does not know whether the command tests the right thing. A checker who
  runs a command the requester proposed should read it first.
- **Without `askers`, it does not prove who asked.** A request's `who` is then what the caller
  says, and "someone other than the requester" compares names: an approver with a key can file a
  request under another name and approve it alone. List `askers` on the rule, beside `keys`, to
  require a signed request and a second key ("Signed requests", above; before 13 Dec 2026 this
  could not be done at all, as a security review of 6 Dec 2026 pointed out). With both, the proof
  is as good as the secrecy of the keys and the protection of the place the rules are kept.
- **A later passing check replaces a failed one** (also noted 6 Dec 2026). That is what lets a
  fix be checked again; it also means that when a rule lists no checkers, any name other than the
  requester's can record the pass. List the checkers on any rule where that matters.
- **No roles or thresholds by amount.** A rule says how many people, not "one from finance and one
  from legal", and it does not read the request's data. Use different rules for different sizes.

- Still open: Gate, signed requests (13 Dec 2026, step 2 of `LEAN-FOR-AGENTS.md`): a rule may list `askers`, and under it every request is signed by its asker for its place in the log, in Python, TypeScript and Go; Rust and lunna carry the rule at level 3. Left: a rule without `askers` works as before, so who asked is then a typed name; `start`, `done` and `fail` are not signed; a request handed in as a slip cannot be signed and is refused under such a rule; one party with two keys is two parties. The comparison of the code with the Lean definition makes cases with keys since 24 Dec 2026 (`gate_diff.py --keys`, 600 cases against `stepKeyed`); it does not make a wrong or missing signature, which the tests of each language and `verify/selftest.py` do.
- Still open: Gate: a later passing check replaces an earlier failed one (row 514 states it; unchanged).
- Still open: Gate and checkers, after row 690: the gate takes `done` on an allowed request with no `start` before it, so a log can show an action as done that was never recorded as started. It is in the SPEC and the proofs are about it as it is. Refusing it would change what the gate accepts and every log written that way, and needs the owner's word. The checkers verify records; nothing in the library gathers evidence from the system an effect acted on.
- Still open: Keeper, toolbox, gate, left at row 865: they are handed the rules as an object, and in an object the last of two rules of one name is all there is. A program that reads a rules file with a JSON reader of its own is not warned; one that uses `read_rules`, `readRules` or `ReadRules` is.
- Still open: Gate, left at row 874: an approval has an end only when the person gives it one, except at the broker, which takes none without. The keeper's own command and nolo sign approvals without an end. The time of a start is not signed, so whoever writes the log can date a start back to when an approval was still good. The theorems on a whole log of many requests, and on a log in several files, are about approvals without an end; for one request, and for every log the checker compiled from Lean accepts, they hold with ends.

## Spec

`specs/level-3/gate/SPEC.md`, `specs/level-3/gate/SCENARIOS.md`
