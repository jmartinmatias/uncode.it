# Where this goes

**The destination:** anyone affected by what an agent did can check, on their own machine and without
trusting the agent, its owner or us, that it was asked for, approved by the people the rules name, and done once.

Five steps, each resting on the one before, written 27 Dec 2026. The sizes come from the dates in `git log`;
most of that work was done by agents.

## 1. The checker is the proved definition (built 27 Dec 2026)

- **What you can do.** Check a log with a program compiled from the Lean definitions the theorems are about, not only with code tested against them. [verify/README.md](verify/README.md), "The Lean checker", says what is proved, what is only tested and what is not checked.
- **The test.** It must agree with the three other checkers on every log of `verify/selftest.py` and `verify/forge.py`. It did: all 341 checks of the first, and 3 000 logs of the second, 1 638 of them good. 100 000 unsigned records took it 2.5 to 2.8 s, the others 3.0 to 3.8 s.
- **What it found.** The three others took a rules file that gives a name twice, and used the last without a word. Fixed, with tests.
- **We would have stopped if** a theorem had needed an axiom of ours or a `sorry`. None did.
- **Size.** Under two hours of one agent, about 1 330 lines of Lean, 470 of them proofs.
- **The owner decides** whether `verify.sh` should insist on it. Today it joins once built, and that needs Lean (3 GB).

## 2. One file that anyone can run

- **What you can do then.** Check a log with one download: no repository, no Lean, no Python. And see that it is this code and no other, because whoever builds it gets the same bytes. Today two builds on one machine gave the same 5.4 MB, and it ran in a folder that held only the C library and `/dev/urandom` (x86-64 Linux).
- **Done when.** Two people on machines of their own get the bytes on the release page, and someone who has never seen this repository tells a good log from a forged one with that page alone.
- **We stop if** two machines cannot give the same bytes. Then it is one more program to believe.
- **Size.** A day. The Python package with one command took less (27 Dec).
- **The owner decides** to publish at all, where, and for which systems.

## 3. The same definition decides before the tool runs

- **What you can do then.** Give an agent a real tool, and a fault in our Python cannot start it unapproved: the broker asks the compiled definition before each start.
- **Done when.** `broker/test_broker.py` passes with a Python gate that says yes to everything: in all 36 attempts nothing is paid before the person signs.
- **We stop if** a start gets more than a second slower on a log of 10 000 records. Checking one took 0.3 s on 27 Dec.
- **Size.** Two days. The broker took one (25 Dec), and nine faults were found in it that same day.
- **The owner decides** whether the broker may need a compiled file. Today it needs Python alone.

## 4. The other side signs for what it received

- **What you can do then.** See what a log leaves out. If the service that was called signs a receipt, a receipt without a record shows a call made around the broker, and a start without a receipt shows one that never arrived. Receipts exist (see below); we found none held against the approvals the rules ask for.
- **Done when.** The checkers refuse, from the log, the rules and the receipts, a payment made past the broker with a stolen password, and a start without a receipt.
- **We stop if** no service in a real project will sign. A receipt from our own side proves nothing new.
- **Size.** Two days for the checkers. Signed requests took one (13 Dec). The service's side is unknown.
- **The owner decides** which service.

## 5. Two parties, one deal

- **What you can do then.** Settle "did your agent order this?" with two files, where today one side believes the other's log. Each keeps its own stamps (`verify/keep.py`) and runs its own checker.
- **Done when.** In a real deal, people who did not build this run both checks. Then each side changes or cuts its log, and the other side's check refuses it.
- **We stop if** no two parties want it for something they already do.
- **Size.** Unknown: it depends on them, not on code.
- **The owner decides** with whom, and what may be shown.

## What others already do

Only the pages linked here were read, on 27 Dec 2026.

- **[Tether](https://arxiv.org/abs/2611.25599) and [LeanGuard](https://arxiv.org/abs/2611.02332)** check an agent's calls against policies in Lean before they run; in Tether one definition both decides and is proved. So that idea is not ours, and for limits on what a call may do, use those. We found in them no approvals by people, no signatures and no log that someone else checks afterwards.
- **[Cedar](https://github.com/cedar-policy/cedar-spec)** proves a model in Lean and tests the code that runs against it, as our other three checkers are tested.
- **[EMILIA Protocol](https://github.com/emiliaprotocol/emilia-protocol)** binds a person's approval to one exact action and has records that are verified offline. It takes approval by passkey, which is easier for a person than our key file, so that is not a step of ours. Its models are bounded, and it says they are not a proof of its code.
- **[Notarized Agents](https://arxiv.org/pdf/2606.04193)** has the receiving service sign a receipt and publish it to a log that others witness. That is better than what we would invent for step 4: build on it.
- **Not read:** two IETF drafts on receipts (`draft-schrock-ep-authorization-receipts`, `draft-farley-acta-signed-receipts`). The site could not be reached from here. Read them before step 4.

## What use has taught

Small helpers were tried in two real projects in Nov 2026 and were not worth a dependency. What got used was
the log with approvals, because a project needed it: its agents marked their own tasks as done. So no new
brick comes before a real project needs one, and steps 4 and 5 start from a real case or not at all.
What is open in the older steps is in [LEAN-FOR-AGENTS.md](LEAN-FOR-AGENTS.md), and in the rest of the
library in [catalog/improving.md](catalog/improving.md).
