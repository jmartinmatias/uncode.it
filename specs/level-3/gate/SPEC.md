# SPEC: gate

## Purpose
An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester ("four eyes"). Every request, approval, denial and completion is a level 2
record, so the log alone shows that each action was allowed when it ran.

## Interface (pseudocode)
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

## Behavior
- A request under a rule with `approval: false` is allowed at once. Under `approval: true` it waits.
- `approve` and `deny` are refused when: the request does not exist ("no such request"), its rule
  needs no approval ("no approval needed"), it was already decided ("already decided": see the next two points),
  the approver is the requester ("self approval"), or the rule lists approvers and this one is not
  among them ("not an approver").
- **An approval may have an end** (27 Dec 2026). `until` is the last time at which it is good: at that
  second it still counts, a second later it does not. What decides is the time of the record that comes,
  never a clock the gate reads itself. Before a record on a waiting or allowed request is judged, the
  approvals whose end is earlier than its time are dropped; with fewer than `needs` left the request
  waits again, and the same person may approve again. Once the action has started nothing is dropped:
  what began in time may end later. An `until` that is not a time is "not a gate record"; one that is
  null is none; a denial has none. Without `until` an approval is good until it is used or taken back,
  as every approval was before that day.
- **A no takes a yes back** (27 Dec 2026). `deny` is accepted while the request waits and while it is
  allowed, until the action starts. Until then a request that was allowed answered "already decided".
- `done` is refused unless the request is allowed or started ("not allowed"). After `done` the
  request is done, so an action is recorded once.
- **Acting on the outside world.** `start` is refused unless the request is allowed, and it moves
  the request to started, so a second `start` is refused: an action starts at most once. Write
  `start`, make it durable, then act. Afterwards write `done`, with the result if there is one, or
  `fail` with the reason. `fail` is refused unless the request is started ("not started") and is
  final. If the caller dies between `start` and the outcome, the request stays started: nobody can
  start it again, and a person has to find out what happened and record `done` or `fail`.
- **Several approvers.** With `needs: n`, the request stays waiting until n different people have
  approved. The same person approving again is refused ("already approved by this person"), and
  so is one under a second name with the same key, when the rule lists `keys` ("already approved
  with this key", 25 Dec 2026). One denial from a permitted approver is final, whatever approvals
  came before. A request under a rule that lists fewer usable approvers than it needs is refused
  ("rule asks for more approvers than it lists"; the requester does not count as usable). This
  count is of names, not of keys.
- **Checks.** Under a rule with `check: true` a request waits until someone other than the requester
  records a passing check: `checked(..., passed, evidence)`, where evidence is whatever they saw
  (a command, its exit code, a fingerprint of its output). Refused: a rule with no check ("no check
  needed"), the requester ("self check"), someone not among the checkers ("not a checker"), a request
  no longer waiting ("already decided"). The last check counts, so a pass after a fail opens the way
  and a fail after a pass closes it again. If the rule also needs approval, an approval is refused
  until the last check is a pass ("not checked"); a denial is not. If it needs no approval, the
  request is allowed on the first passing check. When the rule lists keys, a check is signed like
  an approval, over `["uncode-gate", "check", id, who, when, passed, evidence]`, so a signed fail
  cannot be turned into a pass and the evidence cannot be swapped ("no key for checker", "bad signature").
- A denial is final.
- **Signed approvals.** When the rule lists keys, `approve` and `deny` take a signature: the level 1
  signature, by the approver, of `["uncode-gate", kind, id, who, when]` with kind "approval" or
  "denial", and with `until` as a sixth part when an approval has an end. It is stored in the record's detail as `sig`. Refused: an approver with no listed key
  ("no key for approver"), a missing or wrong signature ("bad signature"). Because the message
  names the decision, the request, the person and the time, a signature cannot be reused for
  another of any of them. `audit` checks every signature again, so someone who rewrites the whole
  log and recomputes every seal still cannot add an approval.
- A request under a rule that is not in `rules` is refused ("unknown rule").
- `requests(rules, log, known)` (Python, TypeScript and Go, 25 Dec 2026): `known` is 1 when the log starts
  with a carry record that the caller has worked out itself, from the file before. That record is then
  not sealed again, and its finished requests are not looked at one by one; everything after it is
  checked as always. The keeper alone uses it.
- Errors read "gate: " followed by the reason. Errors from the record below pass through
  (for example "record: time goes backwards").
- Every function replays the log first and refuses to build on one that does not pass `audit`
  ("gate: the log does not check out").
- `audit` runs the record check, then replays every entry through the same rules as above and
  reports the first entry that should not be there. It also reports "wrong actor" (a `done` not
  written by the requester) and "not a gate record" (an entry of no known kind, or, since 25 Dec 2026, one that answers a request
  and whose own `what` or `rule` says something else: `what` is "approve", "deny", "check", "start",
  "done" or "fail" by the kind, `rule` is the rule of the request). So an entry that
  went around the gate, straight into the record log, is found.
- `audit` takes the rules as an argument: replaying an old log against today's rules shows which
  past actions would not pass now.
- No function changes the log it is given.
- The same steps give the same request id and head in every language.

### Signed requests (13 Dec 2026)
Until now an approval could be signed and a request could not: who asked was a name typed into
the record. A rule may now list `askers`, a table from a name to a public key, as `keys` is for
approvers. Under such a rule:

- **Only a listed asker may ask.** A request from a name the table does not hold is refused: "no
  key for asker".
- **The asker signs the request for its place in the log.** `request` takes `sig`, the level 1
  signature, by the asker, of
  `["uncode-gate", "request", after, who, what, rule, when, data]`, where `after` is the head of
  the log the request is added to: the seal of the record before it, or the chain's genesis value
  for the first record. It is stored in the record's detail as `sig`. A missing or wrong signature
  is refused: "bad signature". `after` is not stored: it is read from the log, the `prev` of the
  request's own link, so nobody can state a place other than the one the request stands at.
- **A signed request is good at one place.** The message names the place, so the same record added a
  second time, at another place in the log or after other records, has a signature that no longer
  checks out, and `audit` refuses the log at that record. A place is the records before it, not a
  file: two logs that begin with the same records have the same places. (Corrected 25 Dec 2026: this
  said "or in another log".) So the start of a log, with nothing left out, copied into a new empty
  log checks out there, the signed approval with it, and the request reads `allowed` a second time.
  Two things tell: a rule that names its log refuses the copy in a log of another name ("A rule names
  its log", below, with what it leaves open), and a head kept elsewhere for each log.
- **The asker's key decides nothing about the request.** An approval, a denial or a check is
  refused ("self approval", "self check") when the key the rule lists for its author under `keys`
  is the key the rule lists for the asker under `askers`, whatever the two names are. The names
  are still compared as before. So with both tables on a rule, "someone other than the asker"
  no longer rests on a typed name: it takes a second key.
- **Two names with one key are one party** (25 Dec 2026). When the rule lists the same key for two
  approvers, only the first approval made with it is taken; the second is refused ("already
  approved with this key"), and `audit` refuses a log that holds both. So `needs: n` takes n keys.
  Until then the gate compared an approver's key with the asker's and not with the other
  approvers', and one person listed under two names could give both approvals. This holds under
  any rule with `keys`, with `askers` or without. It adds one refusal: a log written before, in
  which one key approved twice, no longer checks out. A rule whose approvers hold fewer keys than
  it needs is not refused when a request is made: the request waits until someone denies it.
- **A rule whose `askers` is not a table of texts is refused**: "rule is not well formed". An
  empty table is the same as none.
- `audit` checks every request's signature again, against the `prev` of its link.

A rule without `askers` behaves exactly as before, and a `sig` on a request under such a rule is
kept and not read. A log written before this date checks out as it did.

In the languages: Python, TypeScript and Go carry it in the gate, the keeper, the toolbox and the
kept machine, and sign the same message to the same signature (a fixed example is in the tests of
each). Rust and lunna carry the rule in the gate of level 3. Go reads rules through `ReadRules`,
which refuses a file where any rule's `askers` is not a table of texts. The three checkers of
`verify/` refuse nine forgeries of a signed log (`verify/selftest.py`).

What this leaves open, on purpose:

- **`start`, `done` and `fail` are not signed.** They are written under the asker's name by
  whoever holds the log. What is signed is that the asker asked, and that the approvers approved.
- **A request that arrives as a slip cannot be signed yet.** A slip is written before its place in
  the log is known (`specs/level-4/keeper/SPEC.md`), so under a rule with `askers` the keeper's
  `ingest` refuses it with "bad signature".
- **One party with two keys is two parties to the gate.** The check compares the keys the rules
  list. Handing each key to a different party is the work of whoever writes the rules.
- **The asker's secret key sits where the asker runs.** An agent that signs its own requests
  holds its key in its own process. That proves the request came from the holder of that key; it
  does not stop that process from acting around the gate (`LEAN-FOR-AGENTS.md`, step 8).

### A request names its rule (24 Dec 2026)
Until now a log was judged by whatever rules the checker was handed, and nothing in a request
said which rule was in force when it was asked. A rule may now say `stamped: true`. Under such a
rule:

- **Every request carries the stamp of its rule**, in the record's detail as `stamp`. `request`
  puts it there; the caller passes nothing.
- **The stamp of a rule** is the level 0 hash of
  `["uncode-gate", "rule", { approval, approvers, askers, check, checkers, keys, log, needs, stamped }]`,
  each part in one form: `approval`, `check` and `stamped` true or false; `approvers` and
  `checkers` the list as it is written, empty when absent; `keys` and `askers` the table, empty
  when absent; `needs` the count it means (1 when absent, 0 or 1); `log` the name, and the part is
  left out when the rule names none, so that the stamp of such a rule is the one it always was.
  So the stamp is of what the gate reads, not of how the rule is written: a remark added to a
  rule, under a name the gate does not read, changes nothing, and the order of a list does.
- **A request whose stamp is not the stamp of the rule it is judged by is refused**: "rule does
  not match its stamp". A request without a stamp under a stamped rule: "no rule stamp". `audit`
  checks every request again, so a log handed to a checker with a changed rule is refused at the
  first request under that rule. A change to another rule, or a rule added, leaves the log good,
  unless the two rules then name different logs ("A rule names its log", below).
- **A request that carries a stamp is held to it under any rule**, stamped or not. So taking
  `stamped` off a rule does not free the requests that were asked under it.
- **With `askers`, the asker signs the stamp too.** The signed message is the one of "Signed
  requests" with the stamp added at its end. Whoever holds the log then cannot move a request to
  a changed rule by writing the new stamp in: the signature no longer checks out.
- **An open request keeps its stamp across a roll-over.** `requests` gives the stamp of a
  request that carries one, as `stamp`, so the carry record a new file starts with holds it in
  the row of each open request. The gate reads that record as it reads a request: a row whose
  stamp is not the stamp of the rule it is judged by is refused ("rule does not match its
  stamp"), and so is a row without a stamp under a stamped rule ("no rule stamp"). So the newest
  file alone is refused under a changed rule, without reading the files before it. A request that
  finished in an older file is carried by its id only and is not judged again. (The first build,
  earlier the same day, carried no stamp; a log rolled over by it under a stamped rule is refused
  with "no rule stamp".)
- **A count no language reads alike is refused.** A rule whose `needs` is a whole number above
  2**53 - 1 is not well formed, stamped or not. (Found the same day by comparing the stamps Python
  and TypeScript give for 400 random rules: Python kept 2**53 + 1 as written, TypeScript read
  2**53, and the same rule had two stamps.)
- **A stamped rule is read strictly.** `stamped` that is not true or false, `approvers` or
  `checkers` that are not lists of texts, or `keys` that is not a table of texts: "rule is not
  well formed". (Every rule is, since 25 Dec 2026.)

A rule without `stamped` behaves exactly as before, and a log written before this date checks out
as it did.

In the languages: Python, TypeScript and Go carry it in the gate, and their keeper, toolbox and
kept machine sign the stamp when they hold a key. Rust and lunna carry the rule in the gate of
level 3. All five give the same stamp for the same rule (a fixed example is in the tests of each).
The three checkers of `verify/` refuse seven forgeries of a stamped log (`verify/selftest.py`).

What this leaves open, on purpose:

- **A rule cannot change inside a log.** A log with requests under a stamped rule is tied to that
  rule: change the rule and the log is refused. Changing it means starting a new log. A change of
  rules as a record of its own, allowed by a rule for changing rules, is the second part of step 7
  of `LEAN-FOR-AGENTS.md` and is not built.
- **Without `askers`, the stamp is as good as the head.** Whoever holds the log can write another
  stamp into an unsigned request and seal the log again; only a head kept elsewhere tells
  (`verify/selftest.py` shows it). With `askers` the asker's signature covers the stamp.
- **The stamp covers the rule the request names, not the whole table.** That is what decides the
  request, with one exception since 25 Dec 2026: another rule of the table that names another log
  ("A rule names its log", below). It says nothing about rules the request does not name.
- **The proofs assume a stamp that never gives two rules the same value.** No real hash is like
  that; the theorems say that judging a stamped log by another rule takes a collision.

### A rule names its log (25 Dec 2026)
`audit` is handed the rules and a log, and nothing said which log the rules were for. So the start of
one log, copied into a new empty one, was as good there as in the first. A stamped rule may now
say `log: "<name>"`, the name of the one log it is for.

- **The name is part of the stamp.** So the asker signs it where the rule lists `askers`, and
  an approver signs it through the id of the request. A request asked under one name is refused
  under rules with another name, or with none: "rule does not match its stamp".
- **A name needs a stamp.** `log` that is not a name, or `log` on a rule that does not say
  `stamped: true`: "rule is not well formed". `log` that is null is the same as none.
- **A name is a text that is not empty**, compared character for character. A text that holds a lone
  surrogate, a byte that is not UTF-8, or U+FFFD is not a name. The level 0 hash reads the first two
  as the third, and Go's JSON reader does so before Go sees the text, so two such names could have
  one stamp.
- **The field is `log`, to the letter.** `Log` is refused, as the other names of the gate are in other
  letters: "rule is not well formed".
- **In Go** the rule is typed, and an empty name there means none. `ReadRules`, which reads the rules
  of a file, refuses the whole file when any rule in it has a bad `log`, used or not. The other
  languages refuse only a request under that rule. `verify.sh` then refuses, because one checker does.
- **One table of rules, one log.** A request under a rule that names a log is refused when another
  rule of the same table names a different one: "rules name more than one log". Rules that name
  none may stand beside it.
- **The name comes from the rules, not from the log.** Whoever holds the log can copy everything in
  it, so a name written there would be copied too. The checker must hold the rules itself, and
  know which log it was promised. `verify.sh` prints the name the rules hold; whether that is the log
  you were promised is for you to see.
- **Give every log a name of its own, and a new log a new name.** A log in several files is one log: it
  keeps its name when it goes on in a new file. A name cannot be added or changed while a log runs,
  because that changes the stamp. In a log of one file that holds a request under the rule, the next
  call is refused. After a roll-over the newest file shows it only by a request that was still open;
  with none the keeper goes on, and its `audit` then refuses the log under the old rules and under
  the new.

A rule without `log` behaves exactly as before, and a log written before this date checks out as it
did. One exception: a rule that already carried a remark under the name `log`, in any letters. In other
letters than `log` it is refused. As `log` it is now read as the name of a log. The rule is refused when the remark is not a name or the rule is not stamped, and
otherwise its old stamps no longer match. Nothing is let through that was refused before. Rename the
remark. (`askers` and `stamped` had the same edge.)

All five languages carry the name in the gate and give the same stamp (a fixed example is in the tests
of each). In Rust, code that writes out every field of a `Rule` needs one more; end it with
`..Rule::default()`. The three checkers of `verify/` refuse fifteen forgeries of a log whose rules name it
(`verify/selftest.py`).

What this leaves open, on purpose:

- **Two logs under one name are one log to the gate.** A copy of the start of a log, judged by rules
  with the same name, passes: it is, value for value, the log as it once was, and the gate sees
  only the rules and the log. That includes a log begun again under its old name. The head kept
  elsewhere tells, but only once the first log has gone on: a copy that ends at the head you kept has
  that same head, passes `--head` too, and the action can then run in both logs. So keep the head
  again once the `start` is recorded, and compare it yourself before you act; neither `audit` nor
  `act` takes a head. An outside system that refuses the id of a request it has already carried out
  also tells (the copy has the same id). A name used twice is not noticed by anything.
- **The name holds only what somebody signs.** With `askers` that is the request. Without `askers` it
  is the approvals and checks signed with a listed key, which name the request by its id. Where
  nothing is signed (no `askers`, and no `keys`, or `keys` on a rule that asks for no approval and no
  check), whoever holds the log writes the other stamp in, and the name stops nothing.
- **A carry record written by hand is believed.** The gate believes a carry record that stands first
  ("A log that starts with a carry record", below). It checks the stamp of each open request in it,
  and a stamp is no secret: whoever can write the log file can write one by hand, without a key, with
  any request in it as allowed and the right stamp beside it, also where no log was ever rolled over.
  This is so since 7 Dec 2026, for every rule. The gate's `audit` of that file, and the keeper's
  `find`, take it. The keeper's `audit`, and so `verify.sh`, reads the older files and refuses it, and
  since 25 Dec 2026 the keeper's `act` does so before it runs anything. A program that uses the gate
  without the keeper has to compare the carry record itself.
- **Rules that name no log keep the gap**, also in a table where another rule names one.
- **A gate from before 25 Dec 2026 does not read `log`.** It takes the copy under any name and says
  nothing, and a request it writes under a rule with a name makes a newer gate refuse the log. Change
  every program that writes, acts on or checks a log before its rules get a name.
- **Other texts that are not valid.** Two rules that differ only in such a text, in the name of an
  approver say, can still have one stamp. Only the name of a log is held to valid text.

### A rule that cannot be read is refused (6 Dec 2026)
A rule's `approval` and `check`, when given, must be true or false. Anything else (`1`, `"true"`,
`"yes"`, nothing) used to be read as "no", so a rule meant to require an approval required none;
`request` now refuses with "rule is not well formed", in Python, TypeScript and lunna. `needs`
keeps its rule, that anything which is not a whole number above one means one; Python now reads
`2.0` as 2, as TypeScript does.

Since 25 Dec 2026 every rule is read as strictly as a stamped one, and "rule is not well formed" is
also the answer to:

- **`approvers` or `checkers` that are not lists of texts, or `keys` that is not a table of texts.**
  Nothing is the same as none. Until then `"approvers": "person:ana"`, one text where a list
  belongs, let anyone approve whose name is a part of it ("person", "ana") in Python and TypeScript,
  and `"keys": []` asked for no signature.
- **`approvers` or `needs` without `approval`, or `checkers` without `check`.** Such a rule says who
  decides and not whether anyone has to, and it was read as "no": with `approval` forgotten or
  misspelled the action ran at once. `approval: false` beside a list of approvers is still a rule
  that wants no approval.
- **A name that is one of the nine in other letters** (`"Approval"`, `"Log"`). Any other name is a remark and
  changes nothing, so a misspelled `check` in a rule that lists no checkers is still not noticed.

Go's rules are typed, so there the file is where such a value is met: `ReadRules` refuses all of
this when the rules are read, and reads `2.0` as 2. (Until 25 Dec 2026 Go's JSON reader took nothing
for false and a name in any letters. So `"approval": null` asked for no approval in Go alone, and an
`"Approval": false` behind `"approval": true` opened the rule.) A rule built in Go or Rust code
always holds the two flags. A `needs` that is no number at all (`"2"`) is refused by Go when the
file is read, as before; the other languages read it as one.

### A log that starts with a carry record (7 Dec 2026)
The keeper (level 4) may go on in a new file once its log is long
(`specs/level-4/keeper/SPEC.md`, "A log in several files"). The first record of such a file is a
carry record: what the gate had read from all the files before it. The gate was changed for this,
because the gate alone replays a log and so the gate alone can start from a state that is given.

- A carry record is a level 2 record with who `keeper`, what `carry`, rule `carry` and, in detail,
  `{ kind: "carry", open, ended, ... }`, or in the second form `finished` for `ended`. The keeper adds
  fields of its own, which the gate does not read.
- `open` is a list of the requests that are waiting, allowed or started, oldest first, each
  exactly as `requests` gives it: `{ id, who, what, rule, when, data, status, approvals, checked }`, with `stamp` when the request carries one,
  and with `until` when one of its approvals has an end: a list as long as `approvals` and in its order, each
  the end of that approval, or null (27 Dec 2026). A list of nulls alone is refused, so there is one way to write it.
- `ended` (the third form, 26 Dec 2026) is a list with one row for each request that ended in the file
  before: `{ id, who, rule, how }`, and `key`, `machine` or `slip` where there is one. Those that ended
  in older files are not in it: see "The third form" below.
- `finished` (the second form) holds every other request by its id alone: `{ <rule>: { "done" | "failed" | "denied":
  [ids in text order] } }`, with no empty list and no empty rule. Of a finished request the gate
  reads only its rule and that it is finished, in either form.
- When the first record of a log is a carry record, the replay takes its state from it and then
  goes on record by record as before. A carry record that is not of this shape, names an id
  twice, or gives an open request a status that is not open, is refused: "carry record is not
  well formed". A carry record anywhere but first is "not a gate record".
- An open request in it is held to the rule as if it stood in this file: when its rule is there and
  cannot be read, the log is refused, "rule is not well formed" (25 Dec 2026). Until then only the
  record of a request was asked this, so in a new file `"approvers": "person:anabel"`, a text where a
  list belongs, let `person:ana` approve a request that was carried over. Go and Rust read a rule through
  typed fields, and until 27 Dec 2026 did not ask this of a count that is too large or a log that is no
  name or stands on a rule without a stamp. When its rule is gone, the log
  is refused too, "unknown rule", as it is when the request stands in the file (27 Dec 2026, in
  all five languages). Until then the new file passed the audit, and a request that was approved before
  could still be started, and one that was started could be finished.
- `requests` gives the open requests of the carry record first, then the requests of the log
  itself. A request that finished in an older file is not in the list.
- A record that names a finished request from the carry record is refused with the reason it
  would get with the whole history in one log: an approval or a denial with "no approval needed"
  or "already decided", a check with "no check needed" or "already decided", a start or a done
  with "not allowed", a failure with "not started". Each of these reasons is decided by the rule
  and the status alone, before the gate asks who wrote the record, which is why the id, the rule
  and the status are enough.
- `carry_state(rules, log)` gives `{ open, finished }` for a carry record of the second form written after
  `log`, and refuses a `log` that starts with one of the third form, which does not say what ended before
  it: "gate: the carry record this log starts with does not name every finished request". It
  is a function of the rules and the log alone, so a checker computes it again and compares. A
  caller that already has what `requests` gives for this very log may hand it over as a third argument
  (Python, TypeScript, Go; 25 Dec 2026): the log is then not checked again.
- The gate believes the carry record it is given. Whether it is the one the file before it
  gives is the keeper's `audit` to check, which reads that file.

The rules are proved in Lean on a model (`keeper_roll_*` in `proofs/lean/Uncode/Level4.lean`):
with who asked and who approved forgotten for every finished request, every record is answered as
before, with the same reason. The model has no checks, no signatures and no lists of approvers.
The TypeScript and Go gates read a carry record too (7 Dec 2026, later the same day).

Rust and lunna (7 Dec 2026): both gates take their state from a carry record that stands first,
refuse one that is not well formed or not first, give the carried open requests first in
`requests`, and refuse a start, a done or a failure on a request that finished in an older file
with the reason the whole history gives. Tested against the rules above on one story whose
hashes were made by the Python gate: the head of the carry record, the list `requests` gives
and `{ open, finished }` are the same to the byte. Rust has `carried` and `carry_state`. lunna
cannot make an object whose keys come from data, so it cannot build `finished` itself: it has
`carry_open` (the `open` list, to the byte), `carry_finished` (the same content as a list of
`{ how, id, rule }` in the order of rule, how, id) and `carry_holds(rules, log, detail)`, which
says whether a carry record is the one the log gives. That is the question a checker asks.

The second form of the carry record, in Rust and lunna (7 Dec 2026, the same day). The keeper's
carry record gained `keys` and `machines` (`specs/level-4/keeper/SPEC.md`, "The keys and the
machines"). Rust and lunna have no file keeper, so their gates do what the Python keeper does
when it reads a file. A carry record with neither field is refused by name: the reason is
"starts with a carry record of the first form, without "keys" and "machines": no released keeper
wrote that form, and this keeper does not read it" (`FIRST_FORM` in Rust, `first_form` in lunna),
and it is given before anything else is asked of the record. A carry record whose `file`, `keys`
or `machines` do not have the shape the keeper's spec gives, or that has one of the two fields
and not the other, is "carry record is not well formed". The gate reads nothing from the two
fields: every answer is the one it gave before. The Python and Go gates do not look at them;
their keepers do. The story above is now told with a carry record of the second form, both
fields empty, and its hashes were made again by the Python keeper.

**The third form** (26 Dec 2026, all five languages; why there is one is in `specs/level-4/keeper/SPEC.md`,
"The third form"). A carry record with `ended` in place of `finished` names the requests that ended in the
file before it and no others.

- The gate takes the finished requests it names as it takes those of the second form, and refuses the
  same things about them. The answer to every record is the one it would be with the whole history in one log,
  but for one case: **a record that names a request which ended in a file further back is "no such request"**
  where the whole history says "not allowed", "already decided" and so on. It is refused either way. The
  keeper asks the gate with the carry record that names the request, as a log of its own, and so gives the
  words of the whole history. A program that uses the gate without the keeper has to do the same.
- `ended` is a list; each row has `id` (64 hex characters), `who`, `rule` (texts, not empty) and `how`
  (`done`, `failed` or `denied`), and may have `key`, `machine` (texts) and `slip` (64 hex characters), and nothing else.
  An id that stands twice, there or in `open`, both `ended` and `finished`, or a field of the second form
  beside `ended` (Rust and lunna, which have no keeper to ask that) is "carry record is not well formed".
- A checker computes `ended` again from the file before: `requests` of that file, those that are finished.
  lunna's `carry_ended` gives it and `carry_holds` compares a carry record of either form. The Rust gate
  has no function for it (its tests work it out), and `carry_state` there is for the second form, as here.
- `names_all(carry)` (`namesAll`, `NamesAll`) says which of the two a carry record is: true for the second.

## What it does not do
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

## Proofs
`proofs/lean/Uncode/Level3.lean`, on a model of one request and the events that name it:
`gate_done_needs_approval` (whatever events arrive, in whatever order, a request under a rule that
needs n approvals ends up done only if at least n different people approved it, none of them the
requester, each permitted to approve), `gate_two_approvers` (the case n = 2, spelled out),
`gate_open_needs_check` (under a rule that wants a check, a request that is allowed, started, done
or failed has a passing check behind it, made by someone other than the requester who was
permitted to check), `gate_no_self_check`, `gate_no_approval_unchecked`,
`gate_start_needs_approval` (nothing starts before the approvals are in),
`gate_starts_at_most_once` (whatever events arrive, an accepted history holds at most one start),
`gate_no_restart`, `gate_no_self_approval`, `gate_no_double_approval`, `gate_waiting_cannot_run`,
`gate_final`, `gate_free_rule_runs`, `gate_deny_requester_refused`, `gate_no_unpermitted_approval`,
`gate_no_unpermitted_denial`, `gate_only_requester_starts`, `gate_two_approvals_allow` and
`gate_passing_check_opens` (the gate does open: for two permitted approvers, and for one passing
check when the rule wants only a check), and the lemmas they rest on: 28 theorems.

For approvals that end and for a no after a yes (27 Dec 2026): `stepHeld` is the step above with a time on
every event and an end on every approval. `gate_what_counts_is_good` (a request that is allowed at a
time has as many approvals as its rule asks for, from different people, each good at that time),
`gate_a_start_rests_on_approvals_that_are_good` (whatever events arrive, the same holds for a start, at
the time of the start), `gate_a_no_takes_back_a_yes`, `gate_after_a_no_nothing_runs`,
`gate_a_yes_counts_up_to_its_end` (nothing lapses too early), `gate_held_past_stays` (what has started goes on as before, whatever runs out), and
`gate_without_ends_nothing_lapses` (when no approval has an end, this is the step of the theorems
above). 14 theorems with the lemmas. The theorems on a whole log below, and those on a log in several
files at level 4, are about approvals without an end. The checker compiled from Lean
(`verify/lean/`) runs `stepHeld`, and what it proves of a log it accepts holds with ends.

For signed requests (13 Dec 2026), on the same model with a key for each person: the keyed gate
refuses a decision made with the asker's key and a second approval made with one key, and
otherwise is the gate (`gate_keyed_step_is_a_step`,
`gate_keyed_run_is_a_run`, so every theorem above holds of it); `gate_no_self_approval_by_key` and
`gate_no_self_decision_by_key`; `gate_keyed_approvers_hold_another_key` (whatever events arrive,
every approver holds a key that is not the asker's); `gate_no_second_approval_by_key` and
`gate_keyed_approvers_hold_different_keys` (whatever events arrive, the approvers' keys are all
different); `gate_request_was_signed_by_its_asker` and
`gate_a_request_is_signed_for_one_place` (if the asker never signed the request for a place, no
signature makes the gate take it there); and `gate_done_was_asked_and_approved_under_different_keys`,
which joins them: a request shown as done was signed by its asker for its place, and approved by
enough different people, each permitted, each signing, each with a key of their own, none holding
the asker's key. Twelve theorems. They assume what the theorems on signed approvals assume: a signature that checks out
under a key was made by its holder. Ed25519 is believed to give that; it is not proved here.

**A request names its rule** (24 Dec 2026), on a model where a rule is any value, `stampOf` gives
its stamp, and the gate takes a stamped request only when the stamp is that of the rule it is
judged by: `gate_stamped_request_matches_its_rule`, `gate_wrong_stamp_is_refused`,
`gate_wrong_stamp_refuses_the_log`, and, for a stamp that never gives two rules the same value,
`gate_one_stamp_one_rule`, `gate_stamped_log_has_one_verdict` (two checkers that both accept a
stamped log were handed the same rule and reach the same verdict) and
`gate_stamped_log_is_refused_under_another_rule`. Six theorems. For a rule that names its log
(25 Dec 2026): `gate_named_log_is_refused_under_another_name`, the same for two rules that differ
only in the name. It says nothing about two logs under one name. It takes the copy as it is, its
stamp included: a copy with the other stamp written in passes in this model, which has no signature
on the request. What refuses that one is the signature of the asker or the approver, which covers
the stamp; that is tested, not proved. The model does not have the normal form of a rule or the
hash; that the five languages compute the same stamp is tested.

**A whole log** (25 Dec 2026). The theorems above follow one request and the events that name it,
under a rule that wants approvals or a check. A log holds many requests, their records mixed, and
a rule may want both. On a model of such a log, where the id of a request is the seal of its own
record: `gate_a_request_in_a_log_goes_its_own_way` (where a request stands after the whole log is
where it stands after its own events alone, whatever stands between them; nothing is assumed of
the seal), `gate_in_a_whole_log_nothing_runs_unearned` (a request the log shows as allowed,
started, done or failed has behind it, in the log, the record that asked for it and after that
record everything its rule asks for: the approvals, the check, or both) and
`gate_a_whole_pinned_log_shows_only_what_was_earned` (the same for whoever holds only the head: a
log that verifies and ends at the head that was kept is the true log, and every such request in it
earned it there). The last assumes an ideal seal, as `chain_head_injective` does; with it an id
also names one request (`gate_an_id_names_one_request`). Six theorems with the lemmas. Signatures
and keys are not in this model. A record that asks holds its whole rule there, so the seal covers
the rule. In the code it holds the name of the rule, and a stamp of the rule only when the rule is
`stamped`. So the theorem about a kept head speaks of a checker that was handed the rules the log
was written under: with other rules for the same log and the same head, only a stamped rule tells
("A request names its rule", above). The step of each request is the `step` that the code is compared with
below; the walk through a log of several requests is not compared.

**The code against the definition itself** (28 Nov 2026). The theorems are about `Uncode.L3.step`.
`scripts/gate_diff.py` runs that very definition, through `stepHeld`, which gives it times and ends, through Lean's interpreter
(`proofs/lean/diff/GateDiff.lean`), and the gate in Python, TypeScript, Go, Rust and lunna on the
same random cases (lunna on the first 1,000, its interpreter is slow): a rule (approval or not, from how many, who may approve, a check or not, who may check) and
up to ten approvals, denials, checks, starts, dones and failures by four people, and about half of the
approvals with an end (27 Dec 2026). Each event must be
accepted or refused alike, and leave the request in the same state. Every event goes through each
language's own step, by adding it to the log as a record and asking the gate's audit, so even an
event the public calls cannot make (a start by someone other than the requester) is compared.
With `--keys` (24 Dec 2026) the same is done for signed requests, against `Uncode.L3.stepKeyed`, which `stepHeld` runs for each event:
the rule lists a key for the asker and for each of the four people, one of three keys each, so
some hold the asker's key; the request and every approval, denial and check are signed by their
author. 600 cases, of which about one in five is decided by the key rule; Python, TypeScript, Go
and Rust on all of them, lunna on the first 8 (it checks each signature in its interpreter). It
does not try a wrong or missing signature: the model has none to be wrong, and the tests of each
language and `verify/selftest.py` do that.
It runs in the test suite on 3,000 cases (about 16,000 events): all five languages agree on every
one. To see that it can fail, five faults were planted in the Python gate one at a time (self
approval let through, one person approving twice, done without being allowed, a failed check
counted as passed, one approval taken as enough); each made between 63 and 413 of the 3,000 cases
disagree. This is not a proof that the code is right: it shows the code and the definition the
proofs are about agree on every case tried. Several requests in one log are not part of it, nor is
the stamp of a rule.

## Why It Exists
A record says what happened. A gate decides what may happen, and leaves the proof in the same log.
