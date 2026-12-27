# Where this goes

**The destination:** anyone affected by what an agent did can check, on their own machine and without
trusting the agent, its owner or us, that it was asked for, approved by the people the rules name, and done once.

Five steps, written 27 Dec 2026. Step 2 needs step 1, step 3 needs step 2, step 4 needs only the checkers, and
step 5 needs steps 2 and 4. The sizes come from the dates in `git log`; most of that work was done by agents.

## 1. The checker is the proved definition (built 27 Dec 2026)

- **What you can do.** Check a log with a program compiled from the Lean definitions the theorems are about, not only with code tested against them. [verify/README.md](verify/README.md), "The Lean checker", says what is proved, what is only tested and what is not checked.
- **The test.** It must agree with the three other checkers on every log of `verify/selftest.py` and `verify/forge.py`, with one exception: a log with a file of the form of 7 to 25 Dec 2026 it answers "not checked", also when the others accept it. It did: all 369 checks of the first, and 3 000 logs of the second, 1 694 of them good. 100 000 unsigned records took it 2.5 to 2.8 s, the others 3.0 to 3.8 s.
- **What it found.** Two faults in the three others. They used the last of two rules of one name without a word. And of a log behind a link they looked for words that no stamp covers beside the link, not beside the log. Fixed, with tests.
- **We would have stopped if** a theorem had needed an axiom of ours or a `sorry`. None did.
- **Size.** Under two hours of one agent to build and under one of another to mend, about 1 350 lines of Lean, 470 of them proofs.
- **The owner decides** whether `verify.sh` should insist on it. Today it joins once built, and that needs Lean (3 GB).

## 2. One file that anyone can run

- **What you can do then.** Check a log with one download: no repository, no Lean, no Python. And see that it is this code and no other, because whoever builds it gets the same bytes. Today two builds on one machine gave the same 5.4 MB, and it ran in a folder that held only the C library and `/dev/urandom` (x86-64 Linux).
- **Done when.** Two people on machines of their own get the bytes on the release page, and someone who has never seen this repository tells a good log from a forged one with that page alone.
- **We stop if** two machines cannot give the same bytes. Then it is one more program to believe.
- **Size.** A day. The Python package with one command took less (27 Dec).
- **The owner decides** when. Nothing of this repository is in a registry yet ([catalog/improving.md](catalog/improving.md), item 1).

## 3. The same definition decides before the tool runs

- **What you can do then.** Give an agent a real tool, and a fault in our Python gate cannot start it unapproved: before each start the broker asks the compiled definition about the log. LeanGuard (below) has a proved decision before the call already. What is left for us: the yes is signed with the person's own key, and others can check the same log by the same definition afterwards.
- **Done when.** With a Python gate that says yes to everything, the agent makes the 36 attempts of [broker/README.md](broker/README.md) and nothing reaches the bank before a signed yes. The rest of `broker/test_broker.py` cannot pass with that gate, which also decides what waits and what the person is shown.
- **We stop if** a start gets more than a second slower on a log of 10 000 records. Checking one took 0.3 s on 27 Dec.
- **Size.** Two days. The broker took one (25 Dec), and `BUGS.md` has 20 rows about it since.
- **The owner decides** whether the broker may need a compiled file. Today it needs Python alone.

## 4. The other side signs for what it received

- **What you can do then.** See what a log leaves out. If the service that was called signs a receipt, a receipt without a record shows a call made around the broker, and a start without a receipt shows one that never arrived. The checker gets the receipts from the service or from a public log, never from the broker or its owner, who could leave one out. When the service itself holds back the receipt of a call made around the broker, nobody notices. Receipts exist (below); in what we read, none is held against a log of who had to approve.
- **Done when.** The checkers refuse, from the log, the rules and the receipts, a payment made past the broker with a stolen password, and a start without a receipt.
- **We stop if** no service in a real project will sign. A receipt from our own side proves nothing new.
- **Size.** Two days for the checkers. Signed requests took one (13 Dec). The service's side is unknown.
- **The owner decides** which service.

## 5. Two parties, one deal

- **What you can do then.** Settle "did your agent order this?" with two files, where today one side believes the other's log. The receipt of step 4 stands in both logs and ties them. Each side keeps its own stamps (`verify/keep.py`) and runs its own checker.
- **Done when.** In a real deal, people who did not build this run both checks. Then each side changes or cuts its log, and the other side's check refuses it.
- **We stop if** the other side will not keep a log. Then step 4 is all it can have.
- **Size.** No new program: `keep.py` and the checker of steps 2 and 4 do it.
- **The owner decides** whether the other side may read a whole log, or gets one kept for the deal alone. A part cannot be hidden: that breaks its stamp.

## What others already do

Only the pages linked here were read, on 27 Dec 2026.

- **[LeanGuard](https://arxiv.org/pdf/2611.02332) and [Tether](https://arxiv.org/pdf/2611.25599)** check an agent's calls against policies in Lean before they run; in Tether the definition itself runs. LeanGuard also has a person's yes: bound to one exact call, good once, and part of what is proved. So those ideas are not ours, and for limits on what a call may do, use those. What we did not find in either: a yes signed with the person's own key, and a log that shows a change to someone who does not trust its keeper.
- **[Cedar](https://github.com/cedar-policy/cedar-spec)** proves a model in Lean and tests the code that runs against it, as our other three checkers are tested.
- **[EMILIA Protocol](https://github.com/emiliaprotocol/emilia-protocol)** binds a person's approval to one exact action and has records that are verified offline. It takes approval by passkey, which is easier for a person than our key file, so that is not a step of ours. Its models are bounded, and it says they are not a proof of its code.
- **[Notarized Agents](https://arxiv.org/pdf/2606.04193)** has the receiving service sign a receipt and publish it to a log that others witness. That is better than what we would invent for step 4: build on it. It says itself that a missing receipt proves little and that a log may hold some back.
- **[Signet](https://raw.githubusercontent.com/Prismer-AI/signet/main/README.md)** has receipts signed by the agent and the server, chained and checked offline, and decisions signed for one exact action. Its README says that it does not replace human approval, and shows no check of a log against how many people had to say yes.
- **Not read:** two IETF drafts on receipts (`draft-schrock-ep-authorization-receipts`, `draft-farley-acta-signed-receipts`). The site could not be reached from here. Read them before step 4.

## What use has taught

In Nov 2026 one small helper was tried in one real project and was not worth a dependency; two were searched for
a better place, and there was none. What got used was the log with approvals, because a project needed it: its
agents marked their own tasks as done. So no new brick comes before a real project needs one, and steps 4 and 5
start from a real case or not at all.
What is open in the older steps is in [LEAN-FOR-AGENTS.md](LEAN-FOR-AGENTS.md), and in the rest of the
library in [catalog/improving.md](catalog/improving.md).
