# Lean, but for agents

The idea behind the audit trail, and the eight steps it was cut into on 23 Nov 2026. What comes next is in
[MOONSHOT.md](MOONSHOT.md). The steps stay here because the specs, the changelog and the bug list
name them by number.

## The idea

Lean works because of one arrangement: anyone, or any AI, may propose a proof by any means, and a
small checker that trusts nobody decides whether it holds. You only have to trust the checker, and
it is small enough to trust.

The same arrangement for what agents do: an agent may propose any action or any code. A small part
decides: the rule, the signature, the log, the check. You trust that small part, not the agent.

It is one idea and not the whole of Lean. Lean's checker decides whether a claim is true. This one decides
whether the people a rule names signed, and whether a check passed. It cannot tell whether an action was wise.

## The small part

| Piece | Level | What it does | Standing |
|---|---|---|---|
| hash | 0 | fingerprint of a value | proved, on the assumption it does not collide |
| chain | 1 | a log where an edit shows | proved |
| signature | 1 | who stands behind a value | checked against the official examples; not provable |
| record | 2 | who, what, under which rule, when | proved |
| gate | 3 | allowed only by the rule, with real approval, once | proved ([its rules](catalog/bricks/094-gate.md)) |

"Proved" is said of the rules, on models ([what-proved-means.md](catalog/what-proved-means.md)). A checker runs
these five, valid-text, and the keeper's reading and audit. The keeper's writing and locking, nolo and the
tools around them are not part of what must be trusted.

## The eight steps

1. **An independent checker.** Done 23 Nov 2026: three programs that must agree (`verify/README.md`).
2. **Agents carry keys.** Done 13 Dec 2026, for rules that list `askers` (`specs/level-3/gate/SPEC.md`, "Signed requests"). Left open: the start and the end of an action are not signed, and a request handed in as a slip cannot be.
3. **More kinds of action, with exact rules.** Open: a second real action in a real project that runs only through the gate. A real need picks it, as it picked the first.
4. **The checker follows the proved rules.** Done 27 Dec 2026 in another way than was meant: one checker is compiled from the proved rules, and the other three are held to it. What a rule and a record mean is still only tested (`verify/README.md`, "The Lean checker").
5. **A checker anyone can run**, one file and no repository. Open: step 2 of the new plan.
6. **The head kept out of reach.** Done in part, 25 Dec 2026 (`verify/README.md`, "A stamp kept earlier"). Left open: where the stamps are kept, which only the user can decide; a change between two runs; and the head is not kept on every change by itself.
7. **Rules with a version, tied to each request.** Done in part, 24 and 25 Dec 2026 (`specs/level-3/gate/SPEC.md`, "A request names its rule" and "A rule names its log"). Not built: a change of rules as a record that the rule for changing rules allowed. Until then, changing a stamped rule means starting a new log. It changes what a checker is handed, and waits for the owner's word.
8. **The agent cannot reach the tool except through the gate.** The library alone does not stop it: an agent that holds the password of the payment system can call it directly, leave no record and break no check. Done 25 Dec 2026 on Linux (`broker/README.md`): a program with a user of its own holds the tools, their passwords, the rules and the log. Left open: rules that ask for a check, a second machine, other systems, and proofs, since the broker is tested and not proved.
