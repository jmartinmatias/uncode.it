# Lean, but for agents

Where uncode.it is going, and how to tell when each step is done. Written 23 Nov 2026, after the
first real use. Read `PLAN-REAL-VALUE.md` ("Findings from real use") for why.

## The idea

Lean works because of one arrangement: anyone, or any AI, may propose a proof by any means, and a
small checker that trusts nobody decides whether it holds. You only have to trust the checker, and
it is small enough to trust.

The same arrangement for what agents do: an agent may propose any action or any code. A small part
decides: the rule, the signature, the log, the check. You trust that small part, not the agent.

## The small part, today

| Piece | Level | What it does | Standing |
|---|---|---|---|
| hash | 0 | fingerprint of a value | proved, on the assumption it does not collide |
| chain | 1 | a log where an edit shows | proved |
| signature | 1 | who stands behind a value | checked against the official examples; not provable |
| record | 2 | who, what, under which rule, when | proved |
| gate | 3 | allowed only by the rule, with real approval, once | proved ([its rules](catalog/bricks/094-gate.md)) |

A checker runs six bricks: hash (with valid-text under it), chain, signature, record and gate, and
the keeper's reading and audit on top. Around them, and not part of what must be trusted: the rest of
the keeper (writing and locking), nolo (the agents' language), the tools that use them.

## What Lean has that this does not yet have

| Lean | Here | Standing |
|---|---|---|
| A proof can be re-checked by an independent checker | A log can be re-checked by three programs in three languages; one of them shares code with the tool that wrote the log | **done in part, step 1** |
| The checker is small and its rules are stated exactly | `verify/README.md` states what "verified" means | **done, step 1** |
| Every statement is checked, not just the ones someone remembered | Only actions that go through a gate are checked. Behind the broker an agent has no other way to act, for the tools the broker holds | step 3; **done, step 8**, where the broker is used |
| Who proposed a proof does not matter | Who asked still matters. Under a rule that lists `askers`, the asker signs each request; without the list it is a typed name | **done, step 2**, where the rules list askers |
| The checker itself is proved sound | The rules are proved; that the code follows them is tested, in three languages | step 4 |
| Anyone can run it | It runs from this repository | step 5 |

## The steps

1. **An independent checker.** Done 23 Nov 2026. `verify/verify.sh` re-checks any gate log from two files with three programs that must agree. Done when: the real XenHub log passes, and every forgery of the sample log is refused by every checker. Both hold, with one limit: of the ten forgeries, a log with its newest record cut off is refused only when its head is given (`verify/selftest.py`).
2. **Agents carry keys.** A request is signed by the agent that makes it, so "who asked" is as solid as "who approved". Done when: a request with a wrong or missing signature is refused by every checker, and the self-approval rule no longer rests on a typed name. Done 13 Dec 2026, for rules that list `askers` (`specs/level-3/gate/SPEC.md`, "Signed requests"): the request is signed for its place in the log, the three checkers refuse nine forgeries of such a log (`verify/selftest.py`), and an approval under the asker's own key is refused whatever name it carries; nine theorems on the model in `proofs/lean/Uncode/Level3.lean`. Left open: the start and the end of an action are not signed, a request handed in as a slip cannot be signed, and rules without `askers` work as before.
3. **More kinds of action, with exact rules.** Today: closing a task, and nolo's tools and effects. Each new kind gets a rule that says what must be true before it runs, and what is recorded after. Done when: a second real action in a real project runs only through the gate. The next candidate is chosen by a real need, as the first was.
4. **The checker follows the proved rules.** Today the Lean model and the code are kept in step by shared examples and forgery tests. Done when: every refusal reason in the code maps to a named Lean rule and back, and a generated set of logs is judged the same by the model and by the three checkers.
5. **A checker anyone can run.** One file, no repository. Done when: someone with only the log, the rules, the head and a download can reproduce the verdict.
6. **The head kept out of reach.** A log is only complete against a head its keeper cannot rewrite. Done when: the head is published somewhere else on every change (a second repository, a signed mail, a public timestamp), and the checker reads it from there. A head that is compared but never moved does not stop a copy that ends at that same head: publish it again once a start is recorded, and compare it before acting. Done in part, 25 Dec 2026 (`verify/README.md`, "A stamp kept earlier"): the three checkers take a file of stamps kept earlier and refuse a log that does not hold them all, and `verify/keep.py` checks the log and then keeps its last stamp. Nothing is published: the user runs it where the agent cannot write. Left open: where that is, which nobody but the user can decide; a change made between two runs; and the head is not kept on every change by itself.
7. **Rules with a version, tied to each request.** Today a log is checked against whatever rules file the checker is handed, and nothing in a request says which rules were in force when it was asked. Done when: a request carries the stamp of the rules it was asked under, the checkers refuse a log whose rules do not match that stamp, and a change of rules is itself a record that the rule for changing rules allowed. Done in part, 24 Dec 2026 (`specs/level-3/gate/SPEC.md`, "A request names its rule"): under a rule that says `stamped`, a request carries the stamp of the rule it was asked under, the asker signs it where the rule lists askers, and the three checkers refuse seven forgeries of such a log (`verify/selftest.py`); six theorems on the model in `proofs/lean/Uncode/Level3.lean`. Since 25 Dec 2026 a stamped rule may also name the one log it is for (`log`, the section "A rule names its log"): the start of one log copied into a new log is refused when the rules of the two carry different names and the request or its approval is signed. Under one name the copy passes; a carry record written by hand is refused by the keeper's `audit` and, since 25 Dec 2026, by its `act`, which checks every file of the log before it runs anything. Not built: a change of rules as a record. Until then a log with stamped requests is tied to its rule, and changing the rule means starting a new log.
8. **The agent cannot reach the tool except through the gate.** With the library alone nothing physically prevents it. The gate, the keeper and the toolbox are a library inside the agent's own process, and the process holds whatever credentials its tools need: an agent that calls the payment system directly leaves no record and breaks no check, because only actions that pass through the gate are checked. The log shows that what went through the gate followed the rules; it does not show that everything went through the gate. Done when: the credentials live in a separate process that the agent cannot read (a broker), that process carries out only requests the log shows as allowed, and a test shows an agent with full control of its own process failing to act without a record. Done 25 Dec 2026 on Linux (`broker/README.md`): a program run by a user of its own holds the tools, their passwords, the rules and the log; who is calling comes from the kernel; a yes is signed with a key the broker never sees. `broker/test_broker.py` runs the broker, the agent and the person as three users, and the agent tries to get past it in 36 ways. An older copy of the log, put back from a backup, is noticed, because the broker keeps a record of its own of what it has started. Since 27 Dec 2026 one command installs it, on Linux and on macOS, and [broker/CASES.md](broker/CASES.md) has five tools to copy. Left open: rules that ask for a check, a second machine, Windows, and proofs: the broker is tested, not proved.

**Order, set after an outside review on 8 Dec 2026:** 2 (signed requests), then 7 (rules tied to requests), then 6 (the head kept out of reach), then 8 (the broker). Step 8 is the test to insist on before the gate is relied on for anything an agent could do harm with: without the broker the gate guards a cooperative agent, not a hostile one. Step 2 was built on 13 Dec 2026 on the owner's word; it adds a field and old logs check out as before. The first part of step 7 was built on 24 Dec 2026; it adds a field and old logs check out as before. Its second part, a change of rules as a record, changes what a checker is handed and waits for the owner's word. Step 8 was built on 25 Dec 2026, before step 6; it adds a program and changes no brick.

## What this is not

A way to know an action was wise. The checker shows that the rules were followed and by whom.
Choosing the rules, and reading the evidence, stays with people.

## What has not been shown (24 Nov 2026)

- **The likeness to Lean is one idea, not the whole thing.** A small checker decides, not the proposer. Lean's checker decides whether a claim is true; this one decides whether named people signed and a check passed.
- **The trust column is joined in one place.** Since 24 Nov 2026 four theorems derive properties of the gate from the theorems of the chain below it (`gate_done_on_a_pinned_log_was_approved` is the one to cite): given the head of the log, a log that verifies against it and shows an action as done is the true log, and the action was approved. With signatures on the log, `gate_done_was_approved_and_signed` adds that each approver signed their own approval, and `gate_on_a_record_log` states the guarantees for a dated log kept by the record brick. Two assumptions carry all of this and cannot be proved here: a seal that never collides and a signature nobody can forge. Both are ideals, stronger than what SHA-256 and Ed25519 offer: SHA-256 has colliding inputs and is only believed to make them infeasible to find. So "the true log" means: unless a collision was found or a signature forged. The theorems say nothing about SHA-256 or Ed25519 themselves. What is still not shown: that the code's log, keys and clock are the ones in the model.
- **The proofs are about models, not the code.** See [catalog/what-proved-means.md](catalog/what-proved-means.md).
- **One user, one repository, one signed request.** That is the evidence of real use so far.
- **The three checkers were written by one author**, and each calls its own language's keeper. See `verify/README.md`.
