# Changelog

Written by `scripts/build_changelog.py` from `BUGS.md`; do not edit by hand. Each line is one row there, by its number,
where the full account, the reason and how it was found are given.
Anything marked **chosen** may differ from what a caller relied on; `reports/choices-to-review.md` lists those in full.

## Unreleased

On `main` or a branch, in no package yet. Levels 8 and above are in no package in any case.

352 changes since release 0.1.1: level 8 finished on 7 Dec 2026 (discoverer, and the governor's rules, conflicts and audits), level 9 (philosopher, synthesizer, transcender) and level 10 (mirror, empathy, narrative); Rust and lunna in every comparison with the Lean definitions; the level 0 brick valid-text under hash, record and the keeper; the storage and crash model of level −2; the session-id rule; the broker, and one command, `uncode`, to set it up, answer, watch and check (`OPERATE.md`); four use cases that run (`catalog/use-cases.md`); a checker compiled from the Lean definitions (`verify/lean/`): 178 faults fixed, 93 behaviours chosen where the spec was silent,
43 parts added, 34 spec statements corrected, 4 found and not fixed.

### Not in this release

- Storage, after the fixes of rows 649 to 654: the rule for Windows has never been run on Windows; `submit` into an inbox that already exists does not sync the folder above it, so an inbox left by a `submit` whose sync above failed is used as if its name were on disk (closing it changes what three tests assert); a lock file whose process number is beyond 2^31 makes Python raise a bare OverflowError, where Go calls the process dead and TypeScript alive for ever.
- Depth of values, after rows 655 to 660: Rust's plain value is freed recursively, and its tests stop at 1001 levels; inside the comparison scripts lunna answers values up to 12 deep and skips the deep record cases (its own tests hold 200 and 198).
- Record, seen on 7 Dec 2026 and left by the owner's word: a surrogate pair held as two code points in a Python string is one character to hash and invalid to record. It is in the spec.
- The window brick (count events in the last N seconds) was considered and dropped on 7 Dec 2026: only the gateway would use it, since the login lockout is another rule and the circuit-breaker was left alone. The gateway and the circuit-breaker each keep their own window.
- Decision 2, the long log, is built (rows 677 to 689): a keeper with a limit goes on in a new file, in Python, TypeScript and Go, with the toolbox and the kept machine reading such a log. Left: the default limit of 1 000 is not switched on, so a log rolls over only where a limit was set; since row 849 a carry record names only what ended in the file before it, and a call with a key reads the start of each older file, which grows with the number of files (0.4 s in Python on 60 000 calls in 182 files); the order of the steps of a roll-over on disk is tested with kills, not in the Lean model; Go level 5 has no kill at a chosen moment of a roll-over; Python has no test for an older file cut under the toolbox nor for a carry record that names another machine's step; the Rust and lunna models of level 5 know no log in several files, and lunna writes no carry record; nothing removes or packs older files.
- Decision 11 is done: levels 8, 9 and 10 have one design each, specs written to the code and the clear rules proved (rows 533 to 644).
- Governor: each language keeps a part of its own beside the common one (TypeScript: factories, weights, detected conflicts, structural audit; Go: policies and actions; Python: impact). Those parts are described in the spec and neither proved nor compared.
- Governor, seen and left: TypeScript's `status().audits` stops at 50; Go's `PolicyRequireTag` is checked by nothing and `Approve` and `Promote` keep nothing; rule audit reports are kept without limit.
- Decision 4, held for the owner: the recommended default was to make Python's `Nothing` count as true again. That undoes row 208, which was made to match row 199 (`Err` counts as false), the owner's own earlier word, and brings back `if cache.get(key):` reading a miss as a hit. Not applied without a second yes. The review of 6 Dec also recommends leaving it as it is.
- Gate, signed requests (13 Dec 2026, step 2 of `LEAN-FOR-AGENTS.md`): a rule may list `askers`, and under it every request is signed by its asker for its place in the log, in Python, TypeScript and Go; Rust and lunna carry the rule at level 3. Left: a rule without `askers` works as before, so who asked is then a typed name; `start`, `done` and `fail` are not signed; a request handed in as a slip cannot be signed and is refused under such a rule; one party with two keys is two parties. The comparison of the code with the Lean definition makes cases with keys since 24 Dec 2026 (`gate_diff.py --keys`, 600 cases against `stepKeyed`); it does not make a wrong or missing signature, which the tests of each language and `verify/selftest.py` do.
- Trust, in the order an outside review of 8 Dec 2026 put it (`LEAN-FOR-AGENTS.md`, steps 2, 7, 6, 8): requests are signed only where the rules list askers (step 2, built 13 Dec 2026); a request names the rule it was asked under only where the rule says `stamped` (step 7, first part, built 24 Dec 2026: the stamp of the rule on every request, signed by the asker where the rule lists askers, in the gate of all five languages), and a rule cannot change inside a log: a change of rules as a record is not built, so changing a stamped rule means starting a new log, and without askers a stamp is as good as the head; a stamped rule may name the one log it is for (`log`, 25 Dec 2026), which refuses the start of one log copied into another where the two names differ and the request or its approval is signed, and not where two logs share a name: then only the head tells, once the first log has gone on, and a name used twice is noticed by nothing; the head that makes a log complete is kept wherever the user puts it; and with the library alone nothing prevents an agent from calling a tool directly, since its own process holds the credentials: the broker (step 8, built 25 Dec 2026, `broker/README.md`) holds them in a program of another user, on Linux, for rules without a check. The second part of step 7 and step 6 are not built.
- Keeper, built on the word of the owner on 25 Dec 2026 (row 767): `act` checks every file of the log before it runs anything, so a carry record written by hand runs nothing, in Python, TypeScript and Go. Left: an action on a log in several files reads the whole history, and the first of a process checks it (rows 839, 848 and 849: on 20 000 calls 1.3 s in Python, 0.61 s in TypeScript and 0.70 s in Go, each later one under 0.1 s; with 1 000 signed yeses in the log the first action of a Python process takes 3.8 s), so the first one still grows in step with the log; in a log with files from before 26 Dec 2026 the first look at a call or a machine step many files back reads the files in between (row 855: 3 to 4.6 s for 60 files); `find`, `pending` and the other writes still take the carry record as it stands; a program that writes `start` itself through `update` is not stopped; a log written anew, every file of it, still checks out unless its requests are signed or its head is kept elsewhere.
- Gate: a later passing check replaces an earlier failed one (row 514 states it; unchanged).
- Gate and checkers, after row 690: the gate takes `done` on an allowed request with no `start` before it, so a log can show an action as done that was never recorded as started. It is in the SPEC and the proofs are about it as it is. Refusing it would change what the gate accepts and every log written that way, and needs the owner's word. The checkers verify records; nothing in the library gathers evidence from the system an effect acted on.
- Bug-detector, seen and left: results of overlapping checks on a closed circuit are applied in the order they land with the time they were asked, so a rule's last-alert time can go backwards (model and code agree).
- Registry, found on 7 Dec 2026 by its first use outside its tests (`examples/catalog-on-registry/`) and not changed: since row 670 a rare word wins even by accident ("crash" finds "without crashing"); the cut of a query at 1000 characters counts code points in Python, UTF-16 units in TypeScript and bytes in Go; there is no field for a number, a day or a family; one entry per name and language; nothing is kept between runs; dependents are given one step at a time.
- Comparison with the Lean definitions: 95 of the 98 bricks have one since 25 Dec 2026 (rows 769 to 804 are what the last 13 showed); hash, record and signature are compared between the languages. The three faults found then and left open, rows 773, 774 and 789, were fixed later the same day (rows 844 to 846). Left: inside an event loop Python's `timeout_async` cannot limit a coroutine that blocks that loop; Go's `Off` takes out nobody when it is given a closure, or a method of a plain value or of an interface, that is made anew. Seen and left: the keeper's `keygen` does not catch the error when another keygen wins the race for the key file, where nolo answers "never overwritten".
- Measurement, first run on 7 Dec 2026 (`reports/measurements/`): on a log with no limit every keeper call loads, checks again and rewrites the whole log, so one request grows with the length of the log. The report was made before the roll-over and has no rows for a log with a limit; the figures for one are in the keeper SPEC, "What one call reads".
- Signature: since row 843 the TypeScript check no longer answers as the Node it runs on answers; its tests were run by hand on Node 18, 20, 22, 24 and 26. The rest of the suite has run on Node 22 alone, on two machines: this one and GitHub's runner.
- Chain (level 1): `append` copies the log, so building a log of n entries still costs time growing with n squared, though row 522 removed the larger cost above it.
- Keeper, toolbox, gate, left at row 865: they are handed the rules as an object, and in an object the last of two rules of one name is all there is. A program that reads a rules file with a JSON reader of its own is not warned; one that uses `read_rules`, `readRules` or `ReadRules` is.
- Gate, left at row 874: an approval has an end only when the person gives it one, except at the broker, which takes none without. The keeper's own command and nolo sign approvals without an end. The time of a start is not signed, so whoever writes the log can date a start back to when an approval was still good. The theorems on a whole log of many requests, and on a log in several files, are about approvals without an end; for one request, and for every log the checker compiled from Lean accepts, they hold with ends.
- Keeper: lock files and leftover temporary files written by 0.1.0 are handled the old way and such leftovers are never swept; a number beyond ±(2^53-1), 1e300 included, is now refused where Python alone used to write it (row 517).

### Level 0

**clone**
- fixed (Go): A struct's private fields came out as zero unless the struct was reached through a pointer or a slice: [696]
- fixed (Go): A slice that holds itself (`s[0] = s`) crashed the program with a stack overflow: pointers and maps already copied were remembered, slices were not. [697]
- fixed (Go): A struct with a pointer to its own first field made `Clone` panic: what was already copied was remembered by address alone, and a struct has the address of its first field. [698]

**hash**
- added (scripts): No comparison with the Lean definition carried a deeply nested value for hash, so a planted fault (Python's limit off by one) passed every check. [659]
- fixed (Python): Python's canonical form recursed, so a caller already some 580 frames deep got a bare RecursionError where a caller at the top got the answer or the too-deep TypeError. [667]

### Level 0, 2

**hash, record, valid-text**
- chosen (Python, TypeScript, Go, Rust, lunna): Chosen with the limit: hash refuses a value nested deeper than 200 in every language, not only in Go where the crash was, so one log cannot get two verdicts; record's limit on detail is 198, because a record is sealed as a list holding an object holding the ... [658]

**is-type, list**
- added (lunna): lunna's is-type had no `is_nothing_type`, and its list offered no map, filter, fold or length under the brick's names. [674]

### Level 0 to 5

**keeper, toolbox, gate, agent, cli-tool, hash, record, signature**
- spec corrected (spec): Statements that were wrong: the keeper SPEC and `verify/README.md` said "Python only" of what all three keepers and checkers have done since 7 Dec 2026; the gate SPEC said signed requests are not compared with the model, one paragraph after describing that ... [699]

### Level 0, 4, 5

**keeper, toolbox, kept-machine, hash**
- fixed (TypeScript, Go, Python): One ordinary value broke a log for good: a field left undefined (TypeScript), a nil list or map or a float32 (Go), a member of an `IntEnum` (Python). [727]

### Level 0 to 2

**reasoning patterns**
- spec corrected (20 patterns): Twenty patterns told a model that the rules "hold in every implementation", which the project says it cannot claim. [750]

### Level 0

**valid-text**
- spec corrected (spec): The valid-text SPEC said Python stops near its recursion limit, about 500 levels of lists, and that Python and TypeScript have no limit. [660]

### Level 0, 2

**valid-text, record**
- fixed (Go): Go's check of a value looked 1000 lists and objects down and accepted what lay below, so invalid text under 1001 lists was recorded; TypeScript refused it. [655]

### Level 1

**chain**
- chosen (Python): `verify` and `first_broken` raised TypeError when handed something that is not a list (nothing at all, a number), where TypeScript answers false and position 0. [661]
- fixed (lunna): `verify` and `first_broken` stopped with an error on a link whose entry has no hash, on a link with a part missing, and on nothing or a number in the place of the chain. [778]
- fixed (lunna): An empty text and an empty object verified as a chain. [779]
- spec corrected (spec): "An entry can be any value `hash` accepts" is off by one level: a seal is taken over a list that holds the entry, so an entry nested 200 lists deep has a hash and cannot be appended. [780]

### Level 1, 3

**chain, gate, verify**
- spec corrected (spec): Where the documents said a log is unchanged or is "the true log", they named the assumption (a seal that never collides) as if it were SHA-256's property. [692]

### Level 1

**defer**
- fixed (Python): A waiter that gave up cancelled the work for everybody, and a cancel while the work ran answered "cancelled" although it ran to its end. [712]
- fixed (Python): Work that ended with an error outside `Exception`, or with StopIteration before Python 3.13, left the promise open for ever. [802]
- fixed (Go): The delay counted from the moment its goroutine ran: 20 ms became 28 ms behind a busy caller. [803]

### Level 1, 2

**defer, scheduler**
- fixed (Go): A cancel right after `Defer` or `Schedule` with a delay of 0 still let the function run about half the time: two things were ready at once and Go picks one at random. [713]

### Level 1

**pipe**
- added (Go): Go had no pipe of steps that return an error, though the pipe SPEC states the error rule (the first error comes out and no later step runs). [672]

**race**
- fixed (Python): When every function of `race_settled` failed, the failure given was the last in the order of the arguments whenever two failures landed between two looks of its loop, not the last to arrive. [664]
- fixed (Python): When two functions ended in one turn of the event loop, the one listed first won, not the one that ended first: on a program busy for 50 ms a 30 ms function beat a 10 ms one. [781]
- fixed (Python): `race_settled` ended with CancelledError when one function's own work was cancelled, although another succeeded later. [782]
- fixed (Python): A loser that failed in the same instant as the winner was reported as "Task exception was never retrieved". [783]
- chosen (Python): After a race was given up by a timeout around it, a later failure of one of its functions was reported in the same way. [784]

### Level 1, 2

**race, timeout, split, fetcher**
- fixed (Go): A panic in a function given to race or timeout ended the whole program, even when it had lost the race or its limit was over, and the caller could not catch it. [716]

### Level 1

**retry**
- spec corrected (spec): TypeScript makes at most 50 attempts whatever the limit says, and the SPEC gave only two reasons to stop: the limit, and shouldRetry. [775]
- fixed (Python): A strategy given by the word the SPEC uses (`"linear"`, `"fixed"`) was taken as exponential; only the member of the enum worked. [776]
- fixed (Python): A limit that is not a finite number (NaN, infinity, None) raised an error of the brick's own, and the operation never ran. [777]

**signature**
- fixed (TypeScript): The TypeScript signature check takes its answer from the OpenSSL inside Node. [693]
- fixed (TypeScript): Row 693 fixed: the answer no longer depends on the machine. [843]

**throttle**
- chosen (Go): Seen from inside the throttled function, two runs could be closer than the interval by the time between deciding to fire and running (29.998 ms on 30 measured). [702]
- spec corrected (Python, Go): Row 148 and row 702 said that a run cannot start sooner than one interval after the last one ended. [710]
- fixed (Python, Go): A run could start while the last one still ran, when the function was slower than the interval, and 1 to 3 ms too close to it under load. [791]
- fixed (TypeScript): A call that found a waiting call late, on a busy page, was put in line only after that call's function had run: it was lost when the function threw, and came in the wrong order when the function called or cancelled. [792]

**timeout**
- fixed (Python): The limit did not hold for an async function under the decorator, for a plain function that hands back a coroutine, or for quick work behind eight stuck calls (they shared one pool of threads). [711]
- fixed (Python): `race_with_timeout` gave the work's own TimeoutError as the brick's. [785]
- fixed (Python): `race_with_timeout` started its functions with a limit of 0 or less. [786]
- fixed (Python): `race_with_timeout` picked by chance between two functions that ended one turn of the loop apart: 100 against 100 in 200 races. [787]
- fixed (Python): Past the limit a plain function ran on and could not know, where a coroutine was cancelled. [788]
- found, not fixed (Python): A coroutine that blocks its event loop is not limited: 1.0 s under a limit of 50 ms. [789]
- fixed (Go): `TimeoutWithContext`: when the machine stalls at the wrong moment, work that watches its context can hand back "context deadline exceeded" in place of TimeoutError. [790]
- chosen (Python): A limit inside a limit, or a call of `timeout_async` that was itself cancelled, left the inner work running: 0.4 s of work ran to its end after an outer limit of 50 ms. [835]
- added (Python, TypeScript, Rust): At the limit nothing told a plain function to stop. [836]
- fixed (Python): Row 789 fixed for `timeout` and `race_with_timeout`: a coroutine function runs on an event loop on a thread of its own, so one that blocks it, or that waits for `asyncio.to_thread`, is limited. [846]

### Level 1 to 8

**timeout, retry, pool, batch, monitor, event-bus, bug-detector, observer, debounce, throttle, scheduler, fetcher, api-client, api-gateway, circuit-breaker**
- fixed (TypeScript, Python, Go): A limit or wait longer than a timer can hold, or Infinity, became about 1 ms in TypeScript, a negative time in Go and an OverflowError in Python. [715]

### Level 2

**circuit-breaker**
- fixed (TypeScript, Python, Go): A state-change callback that throws lost a good answer and left old failures counted; in Go, and in Python when a trial was interrupted, every later call was refused for ever. [714]
- chosen (Go): A trial that ended its goroutine (`runtime.Goexit`, which `t.FailNow` calls) was never over: the breaker refused every later call. [793]

### Level 2, 3, 4

**circuit-breaker, fetcher, pool, pipeline, event-bus**
- spec corrected (documents): Five bricks take seconds in Python where the specs and TypeScript take milliseconds under the same name, and no page for users said so. [744]

### Level 2

**emitter**
- fixed (Python): `emit` and `emit_async` looked up the `on_any` listeners after the event's own listeners had run, so one added by them was told and one removed by them was not. [769]
- fixed (Python): `off` did not find a method of an object: two readings of `obj.method` are equal but not the same object, and the code asked for the same one. [770]
- chosen (Python): `emit_async(event, None)` counted as "no data" and called a listener of one argument with none, where `emit(event, None)` passes None. [771]
- chosen (Python): `emit` with no data gave an `on_any` listener the private marker for "no data"; `emit_async` gave None. [772]
- found, not fixed (Python): `TypedEmitter.emit` with no data calls the listener with None. **Not fixed:** listeners of one argument that get None today would then fail. [773]
- found, not fixed (Go): `Off` with a handler takes out other listeners made by the same code: a method of another object, or all closures of a loop. **Not fixed:** Go cannot compare functions. [774]
- spec corrected (documents): The SPEC still said that in TypeScript the error of an async listener is not caught, a few lines below the rule that says where it goes. [834]
- fixed (Python): Row 773 fixed: `TypedEmitter.emit` with no data calls the listener with no argument, as `Emitter` does. [844]
- fixed (Go): Row 774 fixed: `Off` with a handler takes out that function and nobody else's. [845]

**fetcher**
- fixed (TypeScript): With `attemptTimeout`, a `TimeoutError` of the request itself was called "Attempt timed out". [797]
- fixed (Python): `retry` with 0 or fewer attempts made none and answered with an error that held nothing, so a fallback was used although the first way worked. [798]
- fixed (Python): Abandoned requests filled the event loop's pool of threads: a quick fetch behind them was told "timed out" and was never sent, and a program with a 0.2 s limit ended after 3 s. [799]
- fixed (Python): A connection that broke after it was made was an UNKNOWN error, not a network one. [800]

### Level 2, 3

**fetcher, api-client**
- chosen (Python, TypeScript, Go): When a server answered with a redirect to another host, the caller's credentials went along. [722]

### Level 2

**option**
- added (Go, lunna): Go's option had no `from_nullable` and lunna's had no `equals`. [673]

**pool**
- fixed (Python): In both pools the first in line could wait until its limit ran out while the resource was given back 90 times: a waiter was woken and handed nothing. [717]
- fixed (TypeScript): At the closing, the first idle resource that failed to go kept the others from being destroyed. [804]

**record**
- fixed (lunna): `by(log, field, value)` read a field a record does not have as nothing, so a search for nothing in a field no record has returned every record; Python, TypeScript, Go and Rust return none. [645]
- fixed (Python): Making a record from a valid value nested 494 lists deep ended in a bare RecursionError. [656]

### Level 2, 0

**record, hash**
- added (Go): A value that holds itself (`loop[1] = loop`) was accepted by `record.Make`, and `Add` and `hash.Hash` then ended the process. [657]

### Level 2

**scheduler**
- fixed (Python): The classes Scheduler and CronScheduler ran a failing hourly job every 0.1 s, never ran async tasks, and lost tasks whose id was in use. [718]
- fixed (Go): The delay counted from the moment its goroutine ran: 20 ms became 28 ms behind a busy caller. [794]
- fixed (Python): A task that ended with CancelledError or SystemExit gave None as its result. [795]
- fixed (Python): A turn that ended with CancelledError ended the repeating task. [796]

**stream**
- chosen (TypeScript): `zip`, `scan` and `merge` did not tell their source they were done, so a generator's own clean-up did not run. [801]

**transformer**
- added (Python): Python's chainable transformer had no tap. [675]

### Level 3

**api-client**
- fixed (Python, TypeScript): The time limit ended at the headers: a server that sent its body slowly held the call for as long as it liked. [725]

**gate**
- chosen (Python): `start`, `done`, `fail`, `approve` and `deny` checked the whole log twice: once to find the request and once to add the record. [681]
- chosen (Rust, lunna): Two choices where the spec was silent, written in the SPEC and left: a Rust number is a float, so the Rust gate takes a file number written `2.0` as 2 where lunna, Python and Go refuse it; and the Rust and lunna gates refuse a carry record of the first form ... [689]
- fixed (Python, TypeScript, Go, Rust, lunna): The stamp of a rule (24 Dec 2026) was not the same in every language for a rule whose `needs` is a whole number above 2**53 - 1: [695]
- chosen (Python, TypeScript, Go, Rust): Every step of the gate replayed the whole log at least twice: once to see that it checks out and once more for its state. [701]
- chosen (Python, TypeScript, lunna): `approvers` written as one text instead of a list let anyone approve whose name is a part of it ("ana" for "person:ana"), and `keys: []` asked for no signature. [704]
- chosen (Python, TypeScript, lunna): `"Approval": true` was a remark here and a rule that wants approval in Go, so the same file asked for an approval in one language and for none in the others. [705]
- chosen (Python, TypeScript, Go, Rust, lunna): A key listed under two names counted as two approvers, so one person could give both approvals of a rule that needs two. [707]
- fixed (lunna): A count of 2.5 was kept as 2.5 and a name listed twice counted as two approvers, so the same rule had another stamp and another verdict than in the other four languages. [708]
- chosen (Python, TypeScript, Go, Rust, lunna): A signed approval could be sealed again so that its own words said "deny" under another rule, and the audit passed it. [739]
- spec corrected (spec): The SPEC said that a signed request copied to another log no longer checks out. [740]
- fixed (Python, TypeScript, lunna): Whether a rule can be read was asked of the record of a request only. [766]
- fixed (Python, TypeScript, Go, Rust, lunna): An open request carried over into a new file whose rule is no longer in `rules` was let in. [863]
- fixed (Go, Rust): An open request carried over into a new file was not asked whether its rule, still there, is well formed. [864]

### Level 3, 4

**gate**
- chosen (Python, TypeScript, Go, lunna): A rule that lists approvers and forgets or misspells `approval` was read as "no approval needed", and the payment ran at once. [706]

### Level 3, 4, 5, tools, verify

**gate, keeper, toolbox, broker, checkers**
- chosen (Python, TypeScript, Go, Rust, lunna, Lean): A yes never ended. An agent could ask today, get its yes, and make the call weeks later, when what the person had looked at was no longer so. [873]
- chosen (Python, TypeScript, Go, Rust, lunna, Lean): A yes could not be taken back. A person who saw the mistake a minute later, and whose call had not begun, was told "already decided". [874]

### Level 3, 4, 5

**gate, keeper, toolbox, kept-machine, verify**
- spec corrected (spec): Sentences that were no longer true after the ports: the gate SPEC said TypeScript and Go do not know a carry record; the keeper SPEC and `verify/README.md` said they refuse a log in several files; the toolbox SPEC said the first keyed call reads every older ... [687]

### Level 3, 4

**keeper**
- fixed (Go): A rules file with `null` for a whole rule, or for its `approval`, was read as a rule that needs no approval, so the action ran with nobody asked; and an `"Approval": false` behind `"approval": true` opened the rule. [703]

### Level 3

**queue**
- chosen (Python): Reading the queue with `async for` gave a copy and left the message in the line. [831]
- fixed (Python): A push or a close from another thread did not wake a loop that waited in `async for`: it slept until something else woke the event loop. [832]

### Level 3, 7, 8, 9, 10

**store, registry, federation, genesis, discoverer, governor, observer, philosopher, synthesizer, transcender, mirror, empathy, narrative**
- chosen (Python): An async listener never ran, and nothing said so: these 13 bricks call their listeners themselves and dropped what an async one gave back. [833]

### Level 3, 4, 5

**tests of the keeper, the toolbox and the gate's signatures**
- added (Python, TypeScript, Go): Ten guards could be taken out of the code with no test noticing, among them: [753]

### Level 3, 4

**verify**
- fixed (Go): For a log in several files whose carry record writes a count as `8.0`, the Go checker refused the log with the right words and printed 0 records and an empty head, where the Python and TypeScript checkers print the count and the head: [700]

### Level 3, 4, 5

**verify, keeper, toolbox, gate**
- spec corrected (spec): `verify/README.md` said a verified log shows "Nothing ran twice", and the README and two catalog pages said an effect is "done at most once" without condition. [690]

### Level 4, 5, 6, 8

**api-gateway, data-pipeline, notification-system, task-engine, web-service, agent, evolver, factory, governor**
- chosen (Python, TypeScript): Fifteen settings were taken and read by nothing, so whoever set one was told nothing and got nothing. [841]

### Level 4

**auth-system**
- chosen (Go): A failed read of the random source was not looked at when a session id was made, so the id was then sixteen zero bytes, the same for every session, and anyone could name it. [646]
- chosen (Python): A session id was `uuid4`: 122 random bits, random in CPython today but not promised to come from the secure source. [647]
- fixed (TypeScript): The middleware read a token issued elsewhere by rules of its own, so revoking it did not stop it and one without an expiry never ended. [721]
- fixed (TypeScript): The lockout after wrong passwords was avoided by sending the username as a list, so guesses had no limit. [723]
- chosen (Go, Python): Go held its lock while it hashed a password, and Python hashed on the event loop, so anyone sending wrong logins slowed down every other user (in Go from 2 us to 80 ms). [726]

**auth-system, api-gateway**
- fixed (Python, Go): In Python the auth middleware plugged into the gateway let every request through, a revoked token included: it looked inside a dict and got an object. [720]

**bug-detector**
- fixed (Python, TypeScript, Go): The circuit was looked at before the probe and never again: any check that asked while the one trial's probe was out probed too, and each result moved the circuit. [668]
- chosen (Python, TypeScript, Go, Rust, lunna): Whether a manual check while the circuit is open counts as the one trial was open. [669]

**event-bus**
- chosen (Rust): The Rust model matched a pattern with many `**` by trying every way to share out the topic, which takes longer than anyone can wait. [765]

**keeper**
- added (Python, TypeScript, Go): `submit` made a missing inbox and did not sync the folder above it, so a power cut could take a first slip together with its inbox after `submit` had returned. [652]
- added (Python): The `ingest` command printed the slips taken and refused and not the ones skipped, so a slip left in the inbox because its note could not be written was not mentioned at all, though `ingest` reports it. [663]
- fixed (Python, TypeScript, Go): `ingest` removed a slip it found already in the log without the folder of the log ever having been synced, so after a failed folder sync (raised once) a later `ingest` dropped the only other copy of a request not known to survive a power cut. [665]
- added (Python, nolo): A key generation killed between its steps could leave a temporary file holding the secret, and nothing removed it. [666]
- added (Python, TypeScript, Go, Rust, lunna): The carry record of the first form did not say under which key a finished request was asked, nor where a kept machine stood, so the first keyed call or step of a new process read every older file. [679]
- added (lunna): The lunna law `times_never_go_back` asked whether a clock had the type "int", a name lunna never gives (it says "number"), so every clock became 0 and the law ran on one case. [686]
- chosen (TypeScript): A key, an asker or a machine whose name looks like a whole number stands first in a file TypeScript writes, where Python keeps the order of asking: the bytes of the two files differ, the stamps are equal and each reads the other's file. [688]
- fixed (Python, TypeScript, Go): On a system without `/proc` (a Mac), a writer that was killed but not yet collected by its parent (a zombie) still counted as alive, so its lock could not be cleared and every other writer on the log waited for ever. [694]
- spec corrected (spec): The keeper's SPEC and a Lean comment said that a request which stays started had its effect run exactly once. [709]
- fixed (Python, TypeScript, Go): When an effect ended with text that is not valid Unicode, its outcome was not recorded and the request stayed started; the keeper made such text itself when it cut a long reason in the middle of a character. [728]
- chosen (Python, TypeScript, Go): A container that is killed and started again gives its new program the same process number, so the dead program's lock and its running call looked alive for as long as the new one ran. [729]
- spec corrected (spec): The SPEC said that a refused slip is renamed. [731]
- fixed (Python package): With the package installed, `python -m uncode.keeper` did nothing and ended with exit code 0: an approval was not recorded, and an audit of an edited log found nothing wrong. [732]
- added (Python command): The command had no `resolve`, though the SPEC sends a person there after a crash, and `done --as person:ana` was written down as the agent's own word with no trace of ana. [733]
- added (Python command): `pending` showed neither the amount nor the receiver of a payment asked for through the toolbox, so two requests, for 10 and for 9999, looked the same to the person who approves. [734]
- fixed (Go, TypeScript): `resolve` took both answers or neither: an empty reason in Go recorded a payment that never landed as done. [752]
- chosen (Python, TypeScript, Go): `act` and `find` believe the carry record at the start of a log file. [767]
- chosen (Python, TypeScript, Go): Before it runs anything `act` checks every file of the log, and it checked every one again at every action, the stamps of each file three times. [839]
- chosen (Python, TypeScript, Go): The first action of a process on a log of 20 000 calls (61 files, 158 MB) takes 4.3 s in Python, 4.2 s in TypeScript and 4.8 s in Go, where it took 17, 11 and 13 s. [848]
- chosen (Python, TypeScript, Go): The first action of a process still grew faster than the log, because each new file named every request finished before it: on a log of 20 000 calls (61 files) the carry records were 122 of the 158 MB. [849]
- fixed (Python, TypeScript, Go): A writer whose lock was deleted while it worked, and whose log another writer rolled over meanwhile, gave the other's new file the name of the full one. [850]
- fixed (Python, TypeScript, Go): `find` read the older file a request finished in without asking whether it is the one the log goes on from. [854]
- chosen (Python, Go): A rules file that gives a name twice in one object was taken, and the last one was used without a word, by the keeper's own command and by Go's `ReadRules`. [865]
- spec corrected (Python, TypeScript): The SPEC, the README and five examples said to read a rules file with `json.load` or `JSON.parse`, which keep the last of two rules of one name: whoever followed them had the fault of row 865, and TypeScript had no other way. [866]

**keeper, checkers**
- fixed (Go, TypeScript, Python): Some damaged log files were read as whole by one language and refused by the others: bytes that are not UTF-8 and half of a surrogate pair (Go, TypeScript), a second seal of null (Go), a log that is no list and a NaN beside it (Python). [737]

### Level 4, 3

**keeper, gate, verify**
- added (Python, TypeScript, Go): A keeper log was one file for ever, and every call loads, checks and rewrites all of it: one request took 37 ms at 1 000 records and 4.8 s at 100 000 (Python). [677]

### Level 4

**keeper, nolo**
- chosen (Python, TypeScript, Go, nolo): Every failure of the folder sync after a rename was dropped, so a save could return as done without the promise that it survives a power cut. [649]
- added (Python, nolo): Key generation wrote the secret straight into the key file with no sync, so a power cut could leave a key file that was empty or cut, and a key file is never overwritten. [650]
- chosen (Python, TypeScript, Go, nolo): With the rule of row 649, a folder that can be written and not read (so it cannot be opened to be synced) now makes a save fail, where it used to pass in silence. [653]
- chosen (Python, nolo): Key generation now needs a file system with hard links, and when the folder sync fails it removes the new key file and makes no key. [654]

### Level 4, 5

**keeper, toolbox, kept-machine**
- fixed (Python): With the two fields a cold toolbox call read 2 files instead of 11 and took longer than before: 163 ms against 120 ms with a known key, 430 ms against 231 ms with a new one (10 012 records, limit 1 000). [680]
- added (Python, TypeScript, Go): Four gaps in the tests, each shown by a planted fault that went through: a failed step counted as a step of a machine (Python and Go; only `scripts/keeper_diff.py` saw it); the stamp of an older file not checked by the TypeScript toolbox; the last step a ... [685]
- fixed (Python, TypeScript, Go): The result of a call, or the state a machine is in, was taken from an older file after a look at its last stamp alone. [851]
- fixed (Python, TypeScript, Go): In a log with carry records of the second form (written until 26 Dec 2026) an older file written anew, every seal of it, was believed. [855]

### Level 4

**notification-system**
- chosen (TypeScript): A user's quiet hours could name a `timezone`, and nothing read it: the hours were those of the machine that runs the program. [840]
- fixed (Python): A user could switch a channel off (`channels_disabled`), and nothing read it: the message went through that channel all the same. [842]

### Level 4, 5

**web-service, api-gateway**
- fixed (Python): A revoked or expired session went on getting protected pages from the gateway's cache for up to 30 s, and a stranger could send an `x-user-id` of its own to a public route. [724]

### Level 5

**kept-machine**
- fixed (Python, TypeScript, Go): One process with two logs that begin alike took them for one. [852]

**toolbox**
- fixed (TypeScript, Go): The TypeScript and Go toolbox took a key under which a kept machine of the same asker had already recorded a step for a free key, asked again and ran the call, on a log in one file too. [683]
- spec corrected (Python, TypeScript, Go): The example at the top of the toolbox in all three languages gave `send_money` three tries. [691]
- fixed (Python): On a log with a carry record written by hand, a row of its open requests that lacks a name came out of `call`, `story` and `retry` as a `KeyError`, and an older file the gate refuses as a `ValueError`, not as a `ToolboxError`. [853]

**toolbox, kept-machine**
- added (Python, TypeScript, Go): The toolbox and the kept machine read the whole history from the one file, so on a log in several files they stopped with an error (and would otherwise have run a finished call of the same key a second time). [678]
- added (Python): On a full newest file the toolbox and the kept machine read that file a second time from disk under the lock, and the kept machine read one older file twice when its last step and the keyed step were two requests in it. [682]
- fixed (Python): The same call made again under its key was refused as a different call when its args held a tuple, and a call with True in place of 1 was taken for the same call. [730]

**web-service**
- fixed (Go): The service had its own login and token code, which none of the fixes of auth-system reached: a token signed with a secret written in the source, or one with no expiry, opened every protected route. [719]

### Level 7

**registry**
- spec corrected (Python, TypeScript, Go, Rust, lunna): `publish` took levels 0 to 7 only. The rule was written when level 7 was the top of the library, and stayed when levels 8 to 10 were added, so the registry refused 9 of the library's own 98 bricks. [662]
- chosen (Python, TypeScript, Go, Rust, lunna): Search: every word of a query counted the same, a brick's name weighed no more than a word of a description, and a word did not match the start of a longer one ("approve" did not find "approval"; row 529). [670]

### Level 8

**discoverer**
- fixed (Python, Go): The three languages held three different bricks under one name. [533]
- fixed (TypeScript): A name listed twice in one composition made a pair with itself, and a pair was counted once for each way of meeting it, so one primitive could put a pair over the threshold alone. [534]
- fixed (TypeScript): A gap once found stayed for good, with the frequency of its first scan: a pair that a new primitive now covered was still a gap and was still proposed. [535]
- fixed (TypeScript): A council that threw left the proposal "submitted" for good: it could not be submitted again and nothing could decide it. [536]
- chosen (TypeScript): With no council every submitted proposal was accepted with a score of 1.0 that nobody had given. [537]
- chosen (Python, TypeScript, Go): Smaller choices of the common design: proposal ids are `proposal-N` counted in each discoverer (they came from one counter for the whole process, with the clock); a threshold that is not a whole number of 1 or more counts as 1 (the rule of rows 216 and 254); ... [538]
- spec corrected (spec): SPEC.md and SCENARIOS.md described a design no language had: a confidence for each gap with a threshold, evidence records, `maxProposals`, a generated SPEC.md and SCENARIOS.md for each proposal, proposals sorted by status. [539]
- added (Lean, Rust, lunna): The discoverer had no rules: 17 theorems (`discoverer_*`, on a model), the model in Rust and lunna, and scripts/discoverer_diff.py with its Lean, TypeScript and Go runners. [540]

**governor**
- added (TypeScript, Go): Only Python had governance rules with a check, registered conflicts and an audit of primitives against rules; TypeScript and Go had other parts under the same name. [541]
- chosen (Python, TypeScript, Go): Evolving a deprecated rule brought it back as a new active version, and evolving a superseded rule again left two active versions; a superseded rule could be deprecated, and deprecating twice announced it twice. [542]
- chosen (Python, TypeScript, Go): Rules handed out were the governor's own objects, so a caller could set a deprecated rule back to active. [543]
- chosen (Python): Anything was accepted as a rule's check, and the audit that met it failed with TypeError; a conflict severity that was not one of the four was stored and the call then failed with AttributeError while announcing it. [544]
- chosen (Python, TypeScript, Go): Resolving a resolved conflict replaced the first resolution and announced it again (TypeScript's own conflicts already refused); one primitive named twice counted as a conflict. [545]
- fixed (Python, TypeScript): A conflict needed no description and a resolution no words, also for TypeScript's detected conflicts. [546]
- chosen (Python, Go): A check that raised, or answered something that was no violation, stopped the audit, which then reported nothing at all. [547]
- chosen (Python, Go): A change that reached nothing was kept, counted and announced as a cascade in Python, not in TypeScript; Go counted and announced no cascade at all. [548]
- chosen (Python, TypeScript): A cascade depth below zero reached nothing in Python and TypeScript and meant 3 in Go; 1.5 failed in Python at the first cascade and was 1 in TypeScript. [549]
- spec corrected (spec): SPEC.md and its 25 scenarios described `govern`, `stop`, `policies()`, `evolveRules(council, evidence)`, `resolve` with four strategies, `audit(level, language)` with an overall health, and a breakage probability; no language had any of it. [550]

**observer**
- spec corrected (Python, TypeScript, Go): The outlier rule was said to be exact on whole numbers. [768]

### Level 9

**philosopher**
- fixed (Python): The order of a cascade came from a set: four orders under four hash seeds. [576]
- fixed (Python): A merge listed the whole cascade as referring to a or b, b itself among them. [577]
- fixed (Python, TypeScript): There were two graphs: Python's restructure used a `dependents` field the caller had to keep, TypeScript used `composesFrom` for a restructure and `dependencies` for a removal, so moving a primitive above one that depends on it reported nothing. [578]
- fixed (Python): The status of a proposal could be overwritten: accepted, then rejected, then analyzed. [579]
- fixed (Python, TypeScript): `propose` worked with no system loaded; Python's ids came from a counter shared by the whole process and TypeScript's from the clock. [580]
- fixed (Python, TypeScript): Questions piled up on a second call (9 then 18; 4 then 8), and a redundant pair was asked from both sides. [581]
- fixed (Python, TypeScript): There was no budget: 81 and 42 questions for 41 primitives. [582]
- fixed (Python, TypeScript): A system with two primitives of one name, a blank name or a level that is no level was loaded. [583]
- fixed (Python, TypeScript): A merge of a primitive with itself was accepted, and so was a move to level -3, to 1.5 or to no number. [584]
- fixed (TypeScript): In a circle the target was among those it affects, and there was no limit of depth: a chain of 30 gave a depth of 29. [585]
- fixed (TypeScript): A merge added the two lists of dependencies, so one shared dependency counted as 2, and one listed twice counted twice. [586]
- fixed (TypeScript): Severity came from depth only: removing what all the rest stands on was "low". [587]
- fixed (TypeScript): The philosopher kept the caller's own object, so emptying its arrays changed the answers. [588]
- fixed (TypeScript): `generateProposals` called twice doubled the proposals, and a restructure listed every rule as "broken" even for a move to the same level. [589]
- added (Python): There was no `destroy`. Added. [590]
- added (Go): Another brick stood under this name (assumptions, confidence, sources). [591]
- spec corrected (spec): SPEC.md described a fourth design that no code had: an async `question(aspect)`, `simulate(hypothesis)`, a viability formula, evidence, a `destroy` that throws the second time. [592]
- chosen (Python, TypeScript, Go): Choices made where the three differed or the spec said nothing, all written in the spec: impact lines in whole numbers; a dependency on something not in the system is allowed and asked about; a dependency on the same level counts as a violation; the changes ... [593]

**synthesizer**
- fixed (TypeScript, Python): Results piled up across calls: 3, 6, then 9 abstractions for the same domains. [563]
- fixed (TypeScript): Two primitives could get the same partner. [564]
- fixed (TypeScript): A property listed twice scored 1.5 for properties, a similarity of 0.9. [565]
- fixed (TypeScript): Gaps used another measure than the mapping, so a primitive could be both mapped and a gap. [566]
- fixed (TypeScript): A second domain of one id threw; the spec said it replaces the first. [567]
- added (TypeScript, Python, Go): TypeScript and Python did not rank or cap the abstractions; Go cut before ranking. [568]
- chosen (TypeScript): A snapshot cap that was not a number kept all 60 snapshots; a threshold that was not a number found nothing. [569]
- chosen (TypeScript): The synthesizer kept the caller's own object, so a later change by the caller changed its answers. [570]
- fixed (TypeScript): A domain with an empty name, two primitives of one name, or a relationship to a stranger was accepted, and null gave a TypeError. [571]
- chosen (Python, TypeScript, Go): Scores were floating-point and rounded differently in each language. [572]
- added (Python, TypeScript, Go): TypeScript did not announce a domain added or removed; Python and Go had no snapshots and no `destroy`. [573]
- chosen (Python, TypeScript, Go): A mapping did not say whether the relationships are carried over. [574]
- spec corrected (spec): SPEC.md gave a default novelty threshold of 0.5 where all code had 0.2, and described `synthesize(a, b)`, `evaluate`, `isomorphismDepth`, `gapWeight` and a `destroy` that throws; no language had them. [575]

**transcender**
- added (Go): Another brick stood under this name: it compared the elements of two domains and had no layers. [551]
- fixed (Python): Layers went by the number of relationships, so with four concepts building on `heat`, `heat` landed in the top layer. [552]
- fixed (TypeScript): Concepts were the words of a free text, layered by the look of the word: [553]
- added (Python, TypeScript, Go): A circle of concepts was not noticed. A concept that builds in a circle, or on one that does, is listed in `unlayered` and gets no spec item. [554]
- fixed (Python): `roadmap` mapped to the primitive `map` with high confidence, one name being inside the other. [555]
- fixed (TypeScript): The score added 0.2 to a tag overlap of up to 1, so a confidence could reach 1.2. [556]
- fixed (Python): Mappings came unsorted and with the unmapped rows among them. [557]
- fixed (Python): `generate_spec(layers=[])` fell back to layers stored from an earlier call, and the time stamp was the monotonic clock. [558]
- chosen (Python): A primitive could be registered twice, relationships to unknown concepts counted silently, and there was no `destroy`. [559]
- chosen (TypeScript): A threshold that was not a number silently mapped nothing. [560]
- chosen (Python, TypeScript, Go): The three cut a text into words differently. [561]
- spec corrected (spec): SPEC.md described a fourth design: promises, universal patterns, confidence, transcriptions, `specDetail`. [562]

### Level 10

**empathy**
- fixed (TypeScript): Needs came unsorted, so a cap kept the first found, not the most certain. [610]
- fixed (TypeScript): A stored profile went stale as new interactions came in. [611]
- fixed (TypeScript): The profile handed out was the engine's own object, so a caller could change it. [612]
- chosen (TypeScript): A user who had asked nothing was rated advanced. [613]
- chosen (TypeScript): Ids of goals, frustrations and recommendations came from counters shared by all engines and from the clock. [614]
- added (TypeScript): Interactions were kept without bound. `profileDepth` (200) is new; the newest are kept. [615]
- fixed (TypeScript): `profiles()` came in the order the profiles were built. [616]
- chosen (TypeScript): First seen and last seen, of a user and of a frustration, were the first and last to arrive, not the earliest and latest times. [617]
- chosen (TypeScript): A blank user id, an unknown kind, complexity or sentiment, and a time that was no number were accepted. [618]
- chosen (TypeScript): The caller's object was kept as it was, so a later change by the caller changed the history. [619]
- chosen (TypeScript): `maxRecommendations` 0 gave none and a value that was no number gave all. [620]
- fixed (TypeScript): `profile:updated` was announced only by a `buildProfile` called by hand; the spec says `observe` announces it. [621]
- added (TypeScript): Every need and recommendation ever made was kept in memory. [622]
- added (Python, Go): Python (one user fed with signals set by hand) and Go (agent viewpoints and conflicts) were other bricks under this name; both are rewritten wholly to the TypeScript design, Python's 34 tests replaced by 52 and Go's 23 by 25. [623]
- chosen (Python, TypeScript, Go): Choices where the spec said nothing, all written in the spec: no profile below the threshold, and `anticipate` then refuses; `destroy` leaves the engine usable and a second one does nothing; the lines between the levels of expertise are in whole numbers, so ... [624]
- spec corrected (spec): SPEC.md asked for decay, expertise by topic, `adapt(system)`, promises and a `destroy` that throws; no language had them. [625]

**mirror**
- fixed (TypeScript): Every `detectBiases` and `findBlindSpots` added its findings again, so the lists and the events doubled on each call. [594]
- fixed (TypeScript): A bias needed 2 decisions whatever `biasThreshold` said. [595]
- fixed (TypeScript): Only the first pattern of a kind was reported. [596]
- fixed (TypeScript): The recency check looked only at the evidence of the first of the last three decisions, so evidence shared by the last two was missed, and a duplicate was listed twice. [597]
- fixed (TypeScript): A traced decision held the caller's own lists, so it could be changed afterwards. [598]
- fixed (TypeScript): An outcome that was no text was accepted and every later detection threw; a confidence that was no number was accepted. [599]
- fixed (TypeScript): `lastConsidered` was the time of the last early decision, not of the last decision that had the topic. [600]
- fixed (TypeScript): The same untested assumption was listed once for every step, and an alternative that was later chosen stayed listed for ever. [601]
- chosen (Python, TypeScript, Go): Blind spots came in no stated order. They come most severe first: assumed, unexplored, neglected. [602]
- chosen (TypeScript): A second `attach` silently replaced the system and mixed the decisions of the two. [603]
- chosen (TypeScript): `maxJournalEntries` of 0 or less emptied the journal and a value that was no number left it without bound; `biasThreshold` 1 flagged everything. [604]
- chosen (TypeScript): Ids came from counters shared by all mirrors plus the clock. [605]
- chosen (TypeScript): A journal entry held the last five of the piled-up lists. [606]
- chosen (TypeScript): Biases and blind spots handed out could be written to by the caller. [607]
- added (Python, TypeScript, Go): Python (a register of capabilities and limitations) and Go (declared intents against observed actions) were other bricks under this name; both are rewritten wholly to the TypeScript design, Python's 31 tests replaced by 24 and Go's 24 by 28. [608]
- spec corrected (spec): SPEC.md described a fourth design: wrapping `decide`, detach, reflect, selfModelAccuracy, strengths from 0 to 1, a journal entry for each decision. [609]

**narrative**
- fixed (TypeScript): Chapters were cut every 10 events, not where the story turns. [626]
- fixed (TypeScript): `chapters()` was stale after a chronicle, and a report counted 0 chapters unless `formChapters` had been called. [627]
- fixed (TypeScript): Chapter ids changed on every call. They are `ch-N` by place. [628]
- fixed (TypeScript): `maxEventsPerChapter` of 0 looped for ever, and a negative value or one that was no number threw. [629]
- fixed (TypeScript): Each `detectDrift` counted the same drift again: 3 after three calls. [630]
- fixed (TypeScript): One event could be put on an arc any number of times. [631]
- fixed (TypeScript): Words were cut at spaces only, so `Fast, reliable database.` drifted from `fast database`, and a repeated word counted each time. [632]
- fixed (TypeScript): An arc wholly off its mission did not drift before it had 3 events, and any shift event on an arc was a "sudden drift" even when on mission. [633]
- fixed (TypeScript): Coherence was rounded, so 199 aligned events of 200 gave 1. [634]
- fixed (TypeScript): A period with no event, and a period that was no number, reported `High value delivery`. [635]
- fixed (TypeScript): `completeArc` closed an arc a second time and announced it, and `driftsDetected` in a report was every detection ever made. [636]
- chosen (TypeScript): A blank id or title, an unknown kind and a time that was no number were accepted. [637]
- chosen (TypeScript): The caller's object was the history, so changing its id freed the id for another event. [638]
- chosen (TypeScript): The progress of an arc rose with every call, by a step that depended on unrelated events. [639]
- added (Python, TypeScript, Go): The status `abandoned` could not be reached. [640]
- chosen (TypeScript): Ids came from counters shared by all narratives. [641]
- chosen (Python): In the new code a whole-number time too large for a float raised OverflowError. [642]
- added (Python, Go): Python (chapters opened by hand, turning points, tension by the clock) and Go (episodes from sources, themes, one arc for each domain) were other bricks under this name; both are rewritten wholly to the TypeScript design, Python's 27 tests replaced by 70 and ... [643]
- spec corrected (spec): SPEC.md described a fourth design: one arc, coherence as a cosine, stakeholders, promises. [644]

### Documents

**README**
- spec corrected (the program for agents): The program in section 6 named two functions it did not define and opened its log with `keeper.init`, which refuses a log that exists, so it ended in an error at its first restart. [742]

### Tools

**broker**
- fixed (Python): `check` looked at where the paths of the setup lead and not at the links on the way. [805]
- fixed (Python): A broker stopped while it wrote to the log left the lock behind, and after the restart every call was refused until the file was deleted by hand. [806]
- fixed (Python): `check` said ok to `"needs": "2"`, which the gate reads as one yes, to 0 or more yeses than there are approvers, to a key nobody could have made, to a misspelt option of a tool and to a password that cannot be taken out. [807]
- fixed (Python): A tool that ended the program (`sys.exit`) left its call started and the agent without an answer. [808]
- fixed (Python): An agent got past its limit of 50 waiting requests by using the start of its own request ids as keys. [809]
- fixed (Python): On the person's side: a call that was still running could be resolved when only the start of its id was sent, an empty id fitted whichever request was open, a program in the broker's place could write over the screen, and a time in the future was signed. [810]
- chosen (Python): Every signature in the file of the log was checked again at every step, so after 240 approvals one payment took about 9 seconds and calls at the same moment were refused. [811]
- chosen (Python): A rule changed after it had been used (a new key, another approver) made the broker refuse every call, while `check` said ok and no page said how to change one. [812]
- chosen (Python): `agent.py mcp` ended on a message whose params or arguments are not objects, and on very deep brackets. [813]
- chosen (Python): When the system was short of files or threads for a moment, the loop that takes callers ended and the broker with it: every later call was turned away, and a call that ran was left started. [814]
- fixed (Python): The broker refused a rule that names the one log it is for, which the gate had learned the same day in another branch: [829]
- found, not fixed (Python): When an older copy of the log is put back, such as a backup, a call that ran after that copy was made runs again when it is asked for with the same key. **Not fixed:** the log alone cannot show it; the README now says so, and to compare the head before a ... [830]
- chosen (Python): Row 830 fixed: an older copy of the log is noticed. [837]
- fixed (Python): `copy` counted the files whose names look like files of the log and tried again until the count was right. [838]
- fixed (Python): A call that ran before an older log was accepted could still wait in that log for a yes, and nobody was told that it had run. [847]
- fixed (Python): `uncode mcp` (then `agent.py mcp`) answered `initialize` with whatever version of the Model Context Protocol the client named, also one that does not exist, so it claimed to speak versions it does not. [856]
- fixed (Python): A broker that was not there, or that went away before it had answered, was told badly. [857]
- chosen (Python): `copy` wrote the log and the rules for everyone on the machine to read (folder 755, files 644). [858]
- chosen (Python): A slip on the password line of the setup, such as a missing quote, put that line in what `check` and `serve` say, because Python shows the line an error is about. [859]
- added (Python): The broker had no way to turn down args that cannot run before a person was asked: the request waited, the person signed, the tool failed, and the key was used up. [860]
- chosen (Python): The setup of the broker is a Python file, and Python keeps the last of two of one name in a table: a rule `money` that asks nobody, below one that asks two people, was served, and `check` said that nothing unsafe was found. [867]
- fixed (the setup, Python): Where sudo gives a program that it starts as another user the person's own terminal, as it does before 1.9.14 unless told otherwise, an agent started with `sudo -u` could type `uncode approve` into it. [868]
- chosen (Python): Over the tool server, args that stood beside `args` and not in it were dropped without a word, and a person was asked about a call without them. [869]
- fixed (the setup, macOS): On a Mac, `sudo -iu`, which OPERATE.md said to start an agent with, leaves the agent in the login of the person at the screen. macOS runs what is opened in a login, and what is given to launchd there, as the user who logged in: a script of the agent ran as ... [870]
- fixed (the setup, macOS): On a Mac `uncode setup --agent NAME` wrote over a group that has that name: with `--agent admin` the number of the group of administrators became another. [871]
- fixed (Python, macOS): On a Mac, `sudo -u uncode-broker uncode check` and `accept-log`, two steps of "Put a log back", ended in `Permission denied` when typed in a folder that the broker's user may not read, such as most homes. [872]
- chosen (Python): `uncode approve` signed first and showed the request after. [875]
- chosen (Python): A request that needs two people looked the same in `pending` before the first yes and after it: the second person could not see that one had been given, nor by whom. [876]
- chosen (Python): Whoever called an example tool and then wrote rules of their own over the examples was told "the log and RULES do not fit (record 0: unknown rule)", with advice for a file that is missing or a rule that was changed. [877]
- chosen (Python): Over the tool server, a tool that needs both of two people read to the agent like one that needs either: [878]
- chosen (Python): A person's command typed as the agent's user was answered with the names of messages inside the program, and typed with sudo with "user 0 is not known here". [879]
- added (pages): No page listed the fields of a rule and of a tool, how a large amount asks for two people, how to add a person, where the lines for the tool server go, or how to move an agent that runs as the person already. [884]

### L3

**cache**
- fixed (Python, TypeScript): `wrap` gave one caller the answer that belongs to another. [815]
- fixed (Go): A handler for `hit`, `miss`, `set`, `evict` or `expire`, or `OnEvict`, that asked the cache anything waited for itself for ever, and everybody after it; one that panicked left the cache over its size. [816]

### Documents

**catalog**
- spec corrected (the sheets): Sixteen sheets had no interface, though the README says that each sheet gives it: the builder knew one heading of the four in use. [745]

**catalog/using.md**
- spec corrected (Go): The Go steps had not worked since 7 Dec 2026: the list of `replace` lines missed `valid-text`, and the script that shows the steps work failed too, but no test ran it. [743]

### Verify

**checkers**
- chosen (Python, TypeScript, Go): Words that no stamp covers could be put beside a sealed record, or written as a second `entry` in front of the real one, and all three checkers said "verified" with the head pinned. [738]
- chosen (Python, TypeScript, Go): A rules file that gives a name twice in one object was taken, and the last one was used without a word: a reader could see a rule that asks for two people while the log was checked under a second one that asks for none. [861]
- fixed (Python, TypeScript, Go): Given a log through a symbolic link, the three checkers looked for words that no stamp covers in the files beside the link, and not beside the log itself. [862]
- chosen (Python): `uncode verify` and `verify/verify.sh` said why a log is refused and not where, though the checkers know the record. [881]
- spec corrected (Python): `verify/verify.sh` ended with exit code 1 for a log that it could not judge, as for a forged one. [882]

### L5

**cli-tool**
- fixed (Python, TypeScript, Go): Two commands with an option of the same name: only one of them could use it. [817]
- fixed (Go): A handler, a middleware or a hook that panicked ended the program with exit 2, which stands for a usage error, and `AfterAll` was not called. [827]
- fixed (Python, TypeScript): `run` itself failed where it should answer. [828]

### Tools

**council.yml**
- added (the workflow): The Council Evaluation workflow let a model rewrite bricks and pushed the result to the branch without running a test. [756]

### L4

**data-pipeline**
- fixed (Python, TypeScript, Go): The memory for records already loaded held 10,000 (Go 100,000): 100,001 records sent twice were loaded twice, and in TypeScript a source of 10,001 that gives its whole batch on every call never ended. [818]
- fixed (Python, TypeScript, Go): What the caller's own functions do ended the program or the pipeline. [819]

### Documents

**docs/compose.html**
- fixed (the page): The page showed an old recipe while it copied a new one, said nothing when copying failed, put `tap` at the wrong level, and could not be used from the keyboard. [747]

**docs/index.html**
- fixed (the page): The main button copied the wrong text, no pattern opened, and the patterns could not be reached from the keyboard, unless the site was served from the root of the repository. [746]

**docs/taxonomy.html**
- fixed (the map): The map told the owner to decide four faults that were decided on 30 Nov 2026, and left out 35 of the faults without a word. [748]

### L2

**emitter**
- fixed (Python, TypeScript): An async listener that failed ended the whole Node program, since nobody held its promise. [822]

### L4

**event-bus**
- fixed (Python): One handler that was cancelled inside stopped its subscription for good: of six events the first arrived and no later one. [820]
- fixed (Go, TypeScript): Go: `Flush` while others publish ended the program (WaitGroup reused) in 20 of 20 runs; every request left its reply topic behind, so 5,000 requests made `Publish` 1,700 times slower; `Replay` to a one-event subscription gave more than one. [821]

### Examples

**examples**
- fixed (bash): `examples/first-payment/run.sh` went to the network for a TypeScript program when `npm ci` had not been done, and failed or hung where that was not to be had. [883]

**examples/agent-harness**
- fixed (Python): The harness example, which the README names for its first use, gave every tool three tries. [741]

### Lunna

**lunna**
- fixed (the budget): The step budget did not count the work inside `==`, `<`, `show`, `hash` and other built-ins, so a program of under 200 steps could run without end. [763]
- fixed (the runner): Some numbers and texts ended a run in a Python traceback, and one bad file made the runner report other files wrongly. [764]

### N/a

**nolo**
- added (nolo): `nolo format` and `nolo edit` wrote over the source file itself, so a crash while they wrote could leave it cut. [651]
- spec corrected (spec): `specs/nolo/LANGUAGE.md` said "the 18 level 0 bricks and the level −1 probe" pass under `nolo test`; level 0 has 20 lunna files and the suite runs levels 0 to 10, −1 and −2. [676]

### Nolo

**nolo**
- fixed (the effects): Changing one word of a program after an effect had run made the effect run a second time, and the record of the first was lost. [758]
- fixed (two commands at once): Two commands at work on one file could send one approved effect twice, or lose an approval a person had just given. [759]
- fixed (bodies written by a model): A body written by the model could define `all`, `len` or `compare` anew, and the laws of the file then ran on the model's own version. [760]
- fixed (two intents): A file with two intents could not be built when an example or a law named the second one. [761]
- fixed (format, edit): `nolo format` could break a working program (a control character, a small decimal), and `nolo edit rename` changed words in an agent's goal. [762]

### L4

**notification-system**
- fixed (Python, TypeScript, Go): TypeScript kept finished texts by the JSON of their data, and every Error is `{}` in JSON: the second alert went out with the text of the first. [824]

### N/a

**package**
- added (Python): The Python package builder packed only the bricks whose Python folder has the name of the spec. [648]

### Tools

**package.json**
- added (TypeScript): `tsx`, which runs every TypeScript test and the TypeScript checker of logs, was in neither `package.json` nor the lock file, so each new machine fetched whatever version was newest that day. [751]

**packages**
- spec corrected (Python, TypeScript): The Python package said that it runs on Python 3.9, where 25 of its 83 bricks cannot be imported, and neither package carried the licence or the NOTICE. [757]

### Documents

**specs/LEVELS.md**
- spec corrected (levels 6 to 10): The README says that this file describes all levels and that the test suite checks its numbers. [749]

### −2

**storage**
- spec corrected (spec): STORAGE.md gave as a rule that the next `ingest` "counts it as known and removes the file". [671]

### L4

**task-engine**
- fixed (Python, TypeScript, Go): Go: `Resume` woke one of the steps that waited, so a paused run with several never ended; reading results during a run could end the program; `Cancel` ended as failed. [823]

### Tools

**test suite**
- added (TypeScript): A test file whose promise never settles ended early with exit code 0, so the group passed with most of its tests not run. [754]
- added (the lean, verify and go groups): The lean group passed without comparing Go, TypeScript or Rust where their tools were missing, verify left out its writers, and no group ran the test of one log written by Python and Go in turn. [755]

**uncode**
- chosen (Python): `uncode setup --help`, and `--help` or `-h` after any other command, ended with "there is no option --help". [880]

### N/a

**verify**
- added (Python): The cases of `verify/selftest.py` for a log in several files accepted any refusal: every forgery was refused as "no such request" whatever had been forged, and the test passed. [684]

### Verify

**verify.sh**
- fixed (the command): A stamp given with `--head` that was empty, cut short, misspelled, joined with `=` or put before the files was passed over, and a log with its newest records cut off came out as verified with exit code 0. [735]
- fixed (agree.py): A checker that was started and died without a word was dropped, and the log was verified by the two that were left. [736]

### L3

**worker, queue**
- fixed (Python): A task or a message whose inner wait was cancelled was never answered: its place was lost, the ones after it stood still, and `stop` and `drain` never ended. [825]
- fixed (TypeScript, Go, Python): TypeScript worker: the tries went on after `kill` (6 more), and a task killed by a listener of its own start ran all the same, in Python too. [826]

## 0.1.1 (2026-12-06)

Packages: `@uncode/core` 0.1.1 (TypeScript) and `uncode` 0.1.1 (Python), built in `packages/`; the Go and Rust code is
used from the repository at branch `release-0.1.1` (tag `v0.1.1`). The version before was 0.1.0.

30 changes since the deeper review of 6 Dec 2026 (security, the keeper's lock and write path, the 118 choices): 22 faults fixed, 6 behaviours chosen where the spec was silent,
1 parts added, 1 spec statements corrected.

### Level 2

**record**
- fixed (Python, TypeScript, lunna): Row 481's rule was computed by filtering the whole log on every `add`, so building a log took time growing with the square of its length (4000 adds: 7 s in Python, 0.15 s before). [522]
- added (Python, TypeScript, Go, Rust, lunna): The receipt of a log holding entries that are not records looked like any other. [523]
- chosen (Python, TypeScript, Go, lunna): Text that is not valid Unicode (a lone surrogate; in Go, bytes that are not UTF-8) is refused when a record is made. [524]

### Level 3

**gate**
- fixed (Python, TypeScript, lunna): A rule whose `approval` or `check` was not true or false (`1`, `"true"`, `"yes"`) was read as "no", so a rule meant to require an approval required none; Python read `needs: 2.0` as 1 where TypeScript read 2. [513]
- spec corrected (spec): The spec did not say that a request is not signed (so with keys the gate proves who approved, not who asked: an approver can file under another name and approve alone unless the host establishes who is asking), nor that a later passing check replaces a failed ... [514]

### Level 3, 4

**monitor, bug-detector**
- fixed (Python, TypeScript, Go): Rows 232 and 303 chose that a check which throws "counts as not breached", so when a breached threshold's check started crashing, the monitor announced a recovery and the status improved. [525]

### Level 4

**api-gateway**
- fixed (Python, TypeScript, Go): The response cache gave one caller's answer, and its `Set-Cookie`, to another: only the `Authorization` and `Cookie` headers told callers apart (in Python only in two spellings), so a caller named by an `X-API-Key` header was served the first caller's page. [503]
- fixed (Python, TypeScript, Go, Rust, lunna): Requests refused by auth were never rate limited, so credentials could be tried at any rate (in Python since the reorder of 29 Nov; in TypeScript and Go from the start). [504]
- fixed (Go): No limit on a request body and no time limit past the headers: a client that stalled its body held a handler for ever, and a 100 MB body was read whole; every answer was copied into memory, cached or not. [505]
- fixed (Go): A route matched `//admin/panel` as `/admin/panel` while a middleware testing the prefix `/admin` did not see it, so the check was walked around. [506]
- fixed (Go, Python): Go: a cached answer carried the first asker's CORS origin on top of the current one, which browsers reject. [507]

**auth-system**
- fixed (Python, TypeScript): `refresh` believed the user, roles and expiry written on the session object handed in, so a holder of any open session could refresh into one with any roles (and in Python refresh an expired one). [508]
- fixed (TypeScript): The session id `__proto__` passed as an open session, and a revoked session's refresh token still worked when shown with another open session's id; a refresh token was accepted to sign in; `authorize` threw for a role named `constructor`; an unknown token ... [509]
- fixed (TypeScript, Go): The lockout could be walked around: in TypeScript any successful call carrying a username cleared that user's count, so a holder of any valid key kept a victim's count at zero; in Go and TypeScript the test and the count were apart, so 200 guesses sent at ... [510]
- fixed (Go, TypeScript): A token issued elsewhere with the same secret opened a new session on every showing, with a full new life (a 5 s token gave an hour) and again after `Revoke`; one with no expiry never ended. [511]
- fixed (Python, TypeScript, Go): Expired sessions, and in Go revoked ids, were never dropped unless that same session was asked for again, so anyone with one valid credential grew the tables without end. [512]

**bug-detector**
- chosen (Python, TypeScript, Go): Row 306 set the clean readings needed to recover to 1 in all three, down from TypeScript's 3, so the spec's word "consecutive" did nothing. [526]

**event-bus**
- fixed (Python, TypeScript, Go): Python (row 500, 30 Nov): a request could be answered two ways at once, and any subscriber's return value won over the handler that called `bus.reply`, so a logger that returned a number answered every request; a reply now always wins. [528]

**keeper**
- fixed (TypeScript): A short write (a full disk, a file size limit) replaced the good log with a cut-off file, and the write was acknowledged: the audit log was destroyed. [515]
- fixed (TypeScript): With an effect that returns a promise, a failure to save the outcome was caught as a failure of the effect: the effect ran a second time, or a success was recorded as failed. [516]
- fixed (Python, TypeScript, Go): One request or slip could make the log unreadable in another language: [517]
- fixed (Python, TypeScript, Go): A live writer's lock could be judged dead and cleared, and an acknowledged record lost with a clean audit: the owner was host name and pid only (two containers with one host name), a process whose first thread had ended read as a zombie (a rule added on 29 ... [518]
- fixed (Python, TypeScript, Go): Two clearers could both take over a dead clearer's file, and the second then removed a live writer's lock (introduced 29 Nov). [519]
- fixed (Python, TypeScript, Go): When an outcome could not be saved in one 5 s wait, the request stayed "started" with the process alive, against the SPEC ("only a death leaves a request started"). [520]
- fixed (Python, TypeScript, Go): Smaller repairs: the folder is synced after a rename and slips and notes when written; a save keeps the log's mode (0600 became 0644); a log path that is a link stays a link; Go refused no keys in the wrong case; a request whose data said `{"slip": id}` made ... [521]

**task-engine**
- fixed (Python, TypeScript, Go): The rule of rows 216 and 254 (a count below zero means none, a concurrency below 1 means 1) had not reached the task engine: with retries of -1 no step ran, Go reported no error, TypeScript failed with "Error: undefined", and Python's concurrency 0 waited for ... [527]

### Level 5

**agent**
- chosen (Python, TypeScript): Row 312 left the default retries of a failing tool at 3, 1 and 0 while every try is billed, so one failing tool was called 4, 2 or 1 times. [531]

**cli-tool**
- chosen (Go): Row 327 kept "only nil reads the process's arguments", and a nil list is what Go holds after appending nothing, so a caller with no arguments ran the program's own command line. [530]

### Level 7

**genesis**
- chosen (Python, TypeScript, Go): Row 386 refused a spec with "no subsystem", where a subsystem was a sentence longer than three characters: [532]

**registry**
- chosen (Python, TypeScript, Go): Row 365's "whole words only" search cut words only at spaces and a few signs, so "email" was not found in "(email, url)", and Go cut at the space character only, so the three disagreed on a description with a newline. [529]

## 0.1.0 (2026-11-30)

Packages: `@uncode/core` 0.1.0 (TypeScript) and `uncode` 0.1.0 (Python), built in `packages/`; the Go and Rust code is
used from the repository at branch `release-0.1.0` (tag `v0.1.0`). The version before was 0.0.1.

299 changes since 25 Nov 2026 (commit 508a12c): 154 faults fixed, 117 behaviours chosen where the spec was silent,
21 parts added, 3 spec statements corrected, 4 found and not fixed.

### Level 0

**hash**
- fixed (Python, lunna): Text holding a lone surrogate (a JSON escape such as `"\ud800"` gives one) was refused by Python (UnicodeEncodeError) and lunna, while TypeScript hashed it as U+FFFD and Go's JSON reader had already made it U+FFFD: one log, sealed in TypeScript or Go, could ... [482]
- fixed (Go): Go hashed text that is not valid UTF-8 (Latin-1 bytes, say) as raw bytes, but its JSON writer stores each such byte as U+FFFD. [483]
- chosen (Python, TypeScript, Go, lunna): Under the rule of row 482 two keys of one object could be the same text once a lone surrogate (in Go, a byte that is not UTF-8) is read as U+FFFD; the object was then written with the same key bytes twice, an encoding that names no one object. [490]

### Level 1

**debounce, throttle, defer, race, timeout**
- fixed (Go): Their tests shared plain variables with the goroutines of the bricks (a callback writing what the test read after a sleep), which the race detector reports; race's S6 closed the channel a late loser still sends on, which would panic under load. [407]

**pipe**
- fixed (TypeScript): `pipe` took only `(arg: unknown) => unknown` steps, so under strict type checking no typed function could be passed (`pipe((x: number) => x + 1, …)` did not compile) and the result was always `unknown`; `pipeAsync` the same. [404]

**signature**
- fixed (Python, TypeScript, Go, Rust): `verify` accepted public keys of small order. [459]

**timeout**
- fixed (Go): `TimeoutWithContext` took the caller's cancellation for a timeout: cancelled after 10 ms, it said "operation timed out after 1000ms" and ran `onTimeout`. [410]

### Level 2

**emitter**
- fixed (Go): Every unsubscribe built a new list of the event's listeners, so adding and then removing 10,000 listeners took 1 s (Python: 19 ms, TypeScript: 9 ms) and 40,000 took 16 s. [470]

**fetcher**
- chosen (Python): `fallback(primary, secondary)` left the unused `secondary` as it was when `primary` succeeded (or raised): a coroutine never awaited, which Python warns about when it is collected. [406]

**option**
- chosen (Python): `Nothing` was truthy, like any object, so `if cache.get(key):` read a miss as a hit. [208]

**record**
- fixed (Python): `receipt` and `add` crashed (KeyError, TypeError) on a log whose first or last entry is not a record, such a log being one `check` is there to report: [480]
- chosen (TypeScript, Go, Rust, lunna (and Python, row 480)): On a log holding entries that are not records the five languages gave four different answers. [481]

**scheduler**
- fixed (Python): `Scheduler.schedule_repeating` (the class) timed each run from the end of the last one, so a 30 ms task on a 40 ms interval ran every 70 ms: the fault fixed in the function `schedule_repeating` on 24 Nov 2026 was still in the class's own copy, which no test ... [409]

### Level 3

**api-client**
- fixed (Python): The breaker was asked only before the first try, so the tries after it still reached a service the breaker had just opened on. [236]
- chosen (Python): For the breaker a client error (4xx) was neither a success nor a failure, so failures before it still counted. [237]
- chosen (Python): The client's breaker used the level-2 breaker's 10 s window, so failures further apart never opened it; in TypeScript and Go failures in a row count however far apart. [238]
- fixed (Python): Only successful answers went through the response middleware; a 4xx or 5xx skipped it. [239]
- chosen (Python): The default HTTP call blocked inside an `async` method, so a slow request held up every other task on the event loop (none ran during a 200 ms request). [240]
- chosen (TypeScript): With retries on, a 5xx that was still failing after the last try came back as a `NETWORK_ERROR` without its status and body; with one try it was an `HTTP_ERROR` with both. [241]
- fixed (TypeScript, Go): A timeout was not tried again (Go stopped on any timeout, also a try's own), and in TypeScript the time limit sat outside the breaker, which never saw a timeout. [242]
- fixed (TypeScript, Python): TypeScript dropped only one slash on each side, so `http://svc//` and `x` gave `http://svc//x`; Python joined an empty path with no slash. [243]
- chosen (Python, TypeScript, Go): Query values were encoded three ways: Python and Go wrote a space as `+`, Python wrote `True`, TypeScript left `!'()*` as they were. [244]
- chosen (Go): `WithBackoff(0)` was taken as 200 ms. Now 0 means no wait, as a delay of 0 does in Python and TypeScript. [245]

**cache**
- fixed (Python): No lock: two threads moving entries in the LRU list at once left it disagreeing with the map (a key twice in the list, entries the list had lost), so eviction removed the wrong entry. [451]
- fixed (TypeScript): The spec's options `defaultTTL` and `onEvict` were not read (the code reads `ttlMs` and has no evict callback): a cache given them as the spec writes them never expired anything and told no one of an eviction. [456]
- chosen (Python): No `onEvict` at all (TypeScript and Go have it). [458]

### Level 3, 4

**event-bus, task-engine, store, auth-system**
- spec corrected (spec): Holdout scenarios used APIs no language has (decision 14): a `reply` function, `fn(input, deps)`, a default retry, `run(...).id`, `lens.path`, `update` on a transaction's argument. [501]

### Level 3

**middleware**
- fixed (Go): A layer or the handler that panicked took the panic up to the caller of `Run`, instead of stopping the chain with an error. [212]

**monitor**
- fixed (TypeScript): The first alert of a threshold was held back when the clock read less than the cooldown, as if an alert had been sent at time 0 (seen with an injected clock). [227]
- fixed (Go): The cooldown did not hold: Go forgot the last alert on recovery, so a flapping threshold alerted on every flap; it also alerted again every cooldown while a breach lasted, and on every reading with no cooldown. [228]
- fixed (Python, TypeScript): A failed probe emitted an error and nothing else: it was not kept in the history and the status did not change. [229]
- chosen (Go): A failed probe also sent a reading event with an empty value; and all alerts of a reading were sent before all its recoveries. [230]
- fixed (Go): A probe or a check that panicked went up the polling goroutine and ended the program. [231]
- chosen (Python, TypeScript): A check that threw: in TypeScript it ended the check, so the thresholds after it were not looked at; in Python it was dropped without a word. [232]
- fixed (Python, TypeScript): `history(0)` gave every reading (a slice from `-0`), and a negative n cut from the wrong end. [233]
- fixed (Python): The sync `check()` and `start()` with an async probe kept the un-awaited coroutine as the reading's value. [234]
- chosen (TypeScript): `start()` took the first reading only after a whole interval; Python and Go take it at once. [235]
- chosen (TypeScript, Go): A polled reading that came back after `stop` was kept: start takes the first reading at once, and with an immediate stop it landed afterwards (TypeScript always, Go when the polling goroutine ran late). [454]

**pipeline**
- fixed (Python): A retry count below zero ran the stage no times and `run` crashed with `UnboundLocalError` instead of giving a result. [213]
- fixed (Python, TypeScript): Pipelines built from one builder shared their listeners: a listener on one pipeline heard the runs of another. [214]
- fixed (Go): A stage that panicked took the panic up to the caller of `Run`, and nothing was rolled back. [215]
- chosen (Go, TypeScript): The three languages read odd retry counts differently: in Go one below zero gave three tries (retry's own default); in TypeScript 1.5 retried twice. [216]
- chosen (Python): A timeout of 0 failed every call at once; in TypeScript and Go 0 means no timeout. [217]
- found, not fixed (Python, TypeScript): A rollback is given the stage's input and **output**; the spec, and Go, give it the input and the **error**. **Not fixed:** changing it breaks every rollback written to undo what a stage produced, which is what the output is for; the owner's call. [218]
- fixed (Go): An unsubscribe function removed the callback at the position it was added at. [414]
- fixed (Python, TypeScript): Row 218 fixed (decision 5): a rollback is given the stage's input and the error, as the spec and Go say; it was given the input and the output. [492]

**queue**
- chosen (Go): `OnDrain` listeners heard the queue become empty only while someone waited in `Drain`, so a listener alone never heard it; and `Drain` on a queue already empty told them, though nothing had become empty. [411]
- chosen (Python, TypeScript): Its own list of handlers (consume): an unsubscribe removed the first entry holding the same function. [419]
- fixed (Python): A push from a thread without the event loop found no loop and did nothing, so a message pushed so to an idle queue was never consumed; and pushes from several threads could pass `max_size` together. [452]

**queue, worker**
- fixed (TypeScript): The waiting messages (queue) and tasks (worker) were arrays taken off the front with `shift`, which moves every element once an array holds more than about 16,000: taking off 40,000 cost 128 ms, 160,000 cost 21 s, so a backlog made every step slower (queue: ... [468]

**router**
- chosen (Go): Path patterns were matched loosely: the path was split on `/` and empty parts dropped, so `/users/42/`, `users/42` and `/users//42` all fitted `/users/:id`. [219]
- fixed (TypeScript): A `*` in a path pattern was not escaped, so `/a*/:id` was read as a regex and fitted `/aaa/9`. [220]
- chosen (TypeScript, Go): A parameter's name was read differently: TypeScript stopped at `_` (`:user_id` was `user` then the text `_id`); Go took the rest of the segment (`:name.json` was the parameter `name.json`). [221]
- chosen (Python, TypeScript, Go): Regex groups came out differently: Python and TypeScript gave a named group twice (also as `_<position>`); Go gave no unnamed group, and an unused named one as an empty string. [222]
- chosen (Go): `Match` left out the fallback, while Python's and TypeScript's `match` give it. [223]
- fixed (Go): A handler or a predicate that panicked took the panic up to the caller of `Handle`. [224]
- added (Python, TypeScript): No way to mount a router in a router (Go had `Mount`). [225]
- added (Python, TypeScript, Go): No parameter checks in any language. Added: [226]

**state-machine**
- fixed (Go): The context was copied only at its top level, so a map, slice or pointer inside it was shared by the configuration, the live context, the one `Reset` went back to, the one a failed move went back to, and `Snapshot`. [449]

**store**
- fixed (Python): Concurrent updates were lost: the store had no lock, and four threads each adding 1 twenty thousand times lost 9,600 to 17,900 of the 80,000 updates. [209]
- added (Python): No history limit, although the spec describes one: the undo history grew without end. [210]
- found, not fixed (Go): A transaction that calls `Set` or `Update` on the same store waits for ever: [211]
- chosen (Python, TypeScript): Its own list of handlers (subscribe and select): an unsubscribe removed the first entry holding the same function. [418]
- chosen (Python, TypeScript): A subscriber that threw stopped the subscribers after it, and the error came out of the change that told them (set, update, undo, redo, a transaction), after the change was made; the same for subscribers of a `select`. [448]
- fixed (Python): `with store.transaction() as draft:` kept only the draft: [453]
- fixed (Go): Row 211 fixed (decision 3): a transaction that called `Get`, `Set`, `Update`, `SetWith` or `Transaction` on its own store waited for ever. [491]

**worker**
- fixed (TypeScript): The spec's option `timeout` was not read (the code reads `timeoutMs`), so a worker given `{ timeout: 50 }` as the spec writes it had no time limit: a 5 s task came back ok after 5 s. [455]
- chosen (Python): The waiting tasks were a list taken off with `pop(0)`, which moves the rest: 160,000 tasks took 5.1 s. [469]

### Level 4

**api-gateway**
- fixed (Python, TypeScript, Go): The response cache was keyed by the method and URL only, without the credentials: [276]
- fixed (Python): The rate limit and the cache came before the middleware, so a request with no credentials got a cached page past the auth middleware, with a 200. [277]
- fixed (Python, Go): A gateway that was not running still answered requests (Python); in Go nothing answered 503. [278]
- fixed (Python): The CORS header listed every allowed origin in one value (`https://a, https://b`), which no browser accepts. [279]
- fixed (Go): A handler that panicked before writing gave a 500 once, and left an empty `200` in the cache, served to everyone after. [280]
- chosen (TypeScript): Any answer was cached, so a passing `503` stayed as the answer. [281]
- fixed (Go): The rate limit was per address and port, so each new connection was a new client and the limit never held (five requests went through a limit of two), and its window was fixed, not sliding. [282]
- chosen (Python, TypeScript, Go): Small differences: in Python a request exactly a window old still counted; in TypeScript and Go `/health` went through the rate limit or the middleware. [283]
- fixed (Python, TypeScript, Go): The rate limiter kept a client for ever once seen, so a stream of new clients (new addresses, or new `x-client-id` values where that header is read) grew it without end: 5,000 one-off clients were all still kept long after their window. [463]
- fixed (Go): The response cache had no limit (TypeScript and Python keep 1000), and an expired answer went only when its URL was asked again, so each new URL of a 2xx GET added one for good: 1,500 were kept. [464]
- fixed (Python, TypeScript): The rate limit believed the request's own `x-client-id` header (decision 7): a caller chose its bucket, so a new value on each request had no limit at all. [494]

### Level 4, 5

**api-gateway, web-service**
- fixed (Go): The HTTP servers had no timeouts: a client that sent its headers slowly held its connection open for ever (still open after 3 s in the test, where the server now closes it at the header timeout), and enough such clients stop the server answering anyone. [462]

### Level 4

**auth-system**
- fixed (Python, TypeScript): `authorize` let a revoked session act: Python checked only the expiry on the object it was given; TypeScript let it through on purpose ("we allow stateless tokens through"). [265]
- fixed (TypeScript, Go): Revoking did not stop the token. Go: once `Revoke` had dropped the session from the cache, `Session(token)` read the token again as a fresh JWT and gave a new, unrevoked session that `Authorize` accepted; logging in with the token did too. [266]
- fixed (TypeScript): `refresh` checked only the refresh token: a revoked session could be refreshed into a new one, and the same old session could be refreshed again and again. [267]
- fixed (TypeScript): With no permission table, every action was allowed. [268]
- fixed (Python, TypeScript, Go): `authorize` believed the roles (and, in Go and TypeScript, the end) written on the session object it was given: a session object edited to say `admin` could do anything. [269]
- chosen (TypeScript): One circuit breaker counted every failed login of everyone, so five wrong passwords from anyone locked every user out. [270]
- added (Go): Failed logins were not tracked at all: twenty wrong passwords and then the right one logged in. [271]
- chosen (Python): The count of wrong passwords stayed after a lockout ended, so one more wrong password locked the user out again at once. [272]
- chosen (Python): A login with a name that does not exist skipped the password hash, so it answered faster than a wrong password and told which names exist. [273]
- chosen (Python, Go): With no secret given, tokens were signed with the fixed text `default-secret-change-me`, the same for everyone who forgot to set one: anyone could sign tokens for such a system. [274]
- chosen (Go): `WithUsers` kept passwords as given and compared them as text. [275]
- fixed (TypeScript): The spec's option `sessionTTL` was not read (the code reads `sessionTtlMs`), so an auth system given `sessionTTL: 1000` gave an API-key session the one-hour default: still valid five seconds later. [457]
- fixed (TypeScript): Each login copied every session to add one, so logging in slowed with the number of sessions: 2,500 logins took 0.8 s, 10,000 took 15 s. [467]
- fixed (Python, TypeScript, Go, Rust, lunna): A failed-login count was kept for ever for every name ever tried, real or not (decision 15): the table grew without end and anyone could make it grow. [499]

**bug-detector**
- fixed (Python): A rule alerted only when it became active, so an anomaly that went on never alerted again, cooldown or not. [297]
- fixed (TypeScript, Go): A rule that recovered and came back alerted again inside its cooldown: [298]
- fixed (TypeScript): The circuit was the level 2 circuit breaker around the probe, which counts thrown errors; the probes of a function, a stream or a custom target return their errors, so for them the circuit never opened. [299]
- fixed (Go): A dead detector probed again on every tick: the reset was never waited for. [300]
- fixed (TypeScript): The health moved only when an alert was sent: an alert held back by the cooldown changed nothing, and critical never went to degraded when only a warning was left. [301]
- fixed (TypeScript): A windowed rule recovered on any reading without an anomaly, while its window still held enough to meet the threshold. [302]
- chosen (Go): A rule check that panicked took the detector down (the panic came out of `Check` and the loop). [303]
- chosen (Python): An `info` rule degraded the health. Now info rules alert but leave the health as it is, as in TypeScript and Go. [304]
- chosen (Python, Go): A check made by hand ignored the circuit: it probed a dead target and never revived it. [305]
- chosen (Python, TypeScript, Go): No clock could be given; the clean readings before healthy again were 1 in Python and Go and 3, fixed, in TypeScript; and Python's alert carried the state from before the reading. [306]
- added (Python): The `on_state_change` and `on_recovery` callbacks the spec lists were not offered. [307]

**conftest, keeper, toolbox, kept-machine**
- fixed (Python): The test set-up asked for the event loop after each test (`asyncio.get_event_loop()`), which made a new loop, never closed, each time: a socket pair left open per test, and a deprecation warning; and the keeper, toolbox and kept-machine tests opened 39 files ... [408]

**data-pipeline**
- fixed (Python): Under the `stop` policy the run went on after a failure: with a stage failing on the second of four records, the first, third and fourth were loaded. [288]
- fixed (Python, TypeScript, Go): A failed load was not handled by the error policy. [289]
- fixed (TypeScript): A record a stage filtered out (by returning nothing) was passed to the next stage as the object `{ __filtered: true }`, which that stage transformed like a record; what came out was then loaded. [290]
- fixed (Go): Every stage checked the record's id against the same deduplication cache, so with deduplication on and two stages or more, the second stage dropped every record as a duplicate of itself: nothing was loaded. [291]
- chosen (Python): A filter that raised let the record through to the transform and the load. [292]
- chosen (Python, Go): A run that had ended by itself still said it was running; in Go `pipeline:complete` came only from `Stop`. [293]
- fixed (TypeScript): A source is polled until it gives nothing; a source that gives its whole batch on every call, with deduplication on, never ended: every round counted as new though it held only duplicates. [294]
- added (Go): A stage could not filter: a record could only go on or fail. [295]
- added (TypeScript): The dead letter was kept but could not be read. [296]
- fixed (TypeScript): `replay` emptied the deduplication memory for good: every record seen before and not offered again in the replay was loaded again by the next run. [412]
- chosen (Python): `replay` did not remember the records it reprocessed, so a record seen only in a replay was loaded again by a later run. [413]
- chosen (Python, TypeScript, Go): `replay(from, to)` (decision 12): TypeScript ignored both arguments and reprocessed everything, Python took a list, Go had no replay. [498]

**event-bus**
- fixed (Python): A plain (not async) handler was never tried again: its first failure sent the event to the dead letter, whatever `max_retries` said. [255]
- chosen (Python): Wildcards were `fnmatch`: `user.*` also matched `user.a.b` and `user.`, and `?` and `[...]` were wildcards too. [256]
- chosen (TypeScript, Go): Go had no `**`, and its `*` also took an empty part (`user.` matched `user.*`); TypeScript's `**` took empty parts (`user..b`). [257]
- fixed (TypeScript): All deliveries went to one shared worker running ten at a time, so an event that was tried again arrived after a later one: a subscriber got 2 before 1. [258]
- fixed (TypeScript): The `deliver` and `dead-letter` notices named whichever delivery had started last, not the one that ended: an event that always failed was reported delivered, and a delivered one was not reported. [259]
- fixed (Python): Async deliveries each ran on their own, so a retry could let a later event pass an earlier one. [260]
- fixed (Go): `Publish` waited for every handler to finish (a 200 ms handler made it take 200 ms). [261]
- chosen (Go): A one-event subscription stayed until a delivery succeeded, so one whose handler failed got every later event too. [262]
- chosen (Python, TypeScript): Python's `replay` dropped a handler's failure without a word; TypeScript's `replay` and `history` took only the exact topic, where Python and Go take a pattern. [263]
- found, not fixed (Python): `publish` runs a plain (not async) handler before it returns. **Not fixed:** making it return at once needs an event loop for every caller that uses plain functions; the owner's call. [264]
- fixed (TypeScript): Each persistent publish copied the whole log to add one event, so publishing slowed with the length of the log: 10,000 took 112 ms, 20,000 took 1,273 ms. [466]
- fixed (Python): Row 264 fixed (decision 6): with an event loop running, a plain handler runs after `publish` has returned; it ran inside `publish`. [493]
- chosen (Python): Answering a request (decision 14): Python used the handler's return value, TypeScript and Go a reply topic. [500]

### Level 4, 5

**event-bus, auth-system, notification-system, task-engine, agent, cli-tool**
- fixed (TypeScript (and Go's event bus)): Each kept its state in a level-3 store, which keeps every past state for undo (TypeScript: with no limit by default; Go: 100), and each change copied the whole value. [465]

### Level 4

**keeper**
- fixed (Python, TypeScript, Go): A writer that was killed, but not yet collected by its parent (a zombie), counted as alive: its lock was never cleared, and every other writer on the log waited for ever. [204]
- fixed (Python, TypeScript, Go): The lock was created empty and its owner written into it after: a writer killed in between left a lock that said nobody, which no program could tell from a live one, so it needed a person. [205]
- fixed (Python): The toolbox and the kept machine each loaded their own copy of the keeper, each with its own `KeeperError`, so `except keeper.KeeperError` missed an error raised through another brick's copy. [207]
- fixed (Python, TypeScript, Go): `act` saved "start" to the log and only then made the marker that says which live process is carrying the request out. [450]
- fixed (Python, TypeScript, Go): `ingest` wrote a refused slip's note, and `submit` wrote a slip, through whatever stood at that name in the inbox, which agents write to: a link put there to a file of the keeper's owner had that file overwritten with the keeper's JSON (shown: [460]
- fixed (Python, TypeScript, Go): Every save of the log went through a fixed `<log>.tmp`, opened for writing, so a link put at that name by someone who could write to the log's folder (a shared folder, say) had a file of the keeper's owner overwritten with the whole log. [461]
- fixed (Python): A request whose text held a lone surrogate could not be written (the log is written with characters as they are), so the request failed; the TypeScript keeper took it. [485]

**notification-system**
- fixed (Python, TypeScript, Go): A message sent in its user's quiet hours was reported `delayed` (Python) or `pending` (TypeScript, Go) and then nothing kept it: it was never sent. [284]
- fixed (TypeScript): `schedule` for more than 24.8 days ahead (2^31 − 1 ms) sent the message at once: [285]
- chosen (Python, TypeScript, Go): No way to give the system a clock: quiet hours were read from the real clock, a schedule waited by it, and nothing could send what was due at a given time. [286]
- found, not fixed (Go): `UserPreferences` has an `Enabled` field whose zero value is false, so `SetPreferences(u, UserPreferences{Channel: [287]
- chosen (Go): Row 287 fixed (decision 8): `UserPreferences.Enabled`, false when not set, turned off the messages of a user who only chose a channel. [495]

### Level 4, 6

**notification-system, task-engine, evolver, factory**
- spec corrected (TypeScript, Python, spec): Lower bricks listed as "Composed From" and never used (decision 13): notification-system's queue, task-engine's monitor, evolver's agent, data-pipeline and bug-detector, factory's data-pipeline. [502]

### Level 4

**task-engine**
- fixed (Python): A step two levels below a failed one ran: the step between them was marked skipped, and skipped counted as done, so the one below it became ready (and got no input). [246]
- fixed (Python): A workflow with a dependency on a step that does not exist, or with a cycle, was accepted, and its run gave Ok with those steps never run. [247]
- chosen (Python, TypeScript, Go): Two steps with one name were accepted: the second hid the first (Python, TypeScript) or they were merged (Go). [248]
- chosen (Python): A step's `retries=0` was read as "not set", so a step could not ask for no retries when the engine had some. [249]
- fixed (TypeScript): The `concurrency` option was read and never used: every step of a layer started at once. [250]
- chosen (TypeScript): A step was given the outputs of every step that had run so far, not only of the steps it depends on. [251]
- chosen (Python, TypeScript, Go): What happened after a failure differed: Python ran the rest of the wave and the other branches, Go still started steps that had become ready, TypeScript gave the result while the rest of the layer ran on. [252]
- chosen (Go): Go started a step as soon as its dependencies were done; Python and TypeScript run in waves. [253]
- chosen (Go): `WithConcurrency(0)` made the first step wait for ever. [254]

### Level 5

**agent**
- fixed (Python): A plan from `planner_fn` never passed the allowlist or the denylist: any tool in it ran. [308]
- fixed (Python, TypeScript, Go): The cost limit did not stop the call that would pass it. [309]
- fixed (Python, TypeScript, Go): The step limit did not hold as a limit on calls: [310]
- chosen (Python, TypeScript): A failed try cost nothing and did not count as a step, though the tool was called. [311]
- chosen (TypeScript, Go): The tries were not the agent's: TypeScript's were the task engine's, one more whatever the safety settings; Go did not try a failed call again. [312]
- chosen (Go): After the guardrails refused a step, the planner's `Replan` was asked for steps around it, and they ran. [313]
- added (TypeScript): There was no denylist. Now `deniedTools`. [314]
- chosen (Python, TypeScript): A run that ended on a refusal or a failed tool said only "One or more steps failed" (the task engine's words), so a refusal could not be told from a failure. [315]
- fixed (Go): The same fault as row 414, in this brick's own event bus: an unsubscribe function removed the subscription at the position it was added at, so once an earlier one was removed it removed another subscription, or none; and calling it twice removed a second one. [417]
- chosen (TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [420]
- chosen (TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [434]

**cli-tool**
- fixed (Python): A command could not take arguments: argparse refused any word after the command ("unrecognized arguments", exit 2). [316]
- fixed (Python): Only one level of subcommands was resolved: a third level (`a b c`) was a usage error. [317]
- chosen (Python): argparse took any unambiguous start of an option for the option (`--verb` for `--verbose`), and refused an option of a parent command after its subcommand. [318]
- chosen (Python): `--help`, `--version` and usage errors were printed by argparse to the process's own stdout and stderr; the result's output was empty. [319]
- fixed (TypeScript): An unknown option was taken as a flag set to true, so a mistyped option ran the command. [320]
- chosen (TypeScript): `--name=value` was read as an option called `name=value` (set to true), and a value that started with `-` was not taken (`--offset -5`). [321]
- chosen (TypeScript): Any command's options were taken by every command, and only the last command's required options were checked. [322]
- chosen (TypeScript): No command was exit 0 with the help. Now it is a usage error (exit 2), with the help in the error, as in Python and Go. **One existing TypeScript test changed** (`no args shows help`). [323]
- chosen (Go): `--` was read as an option with no name, a usage error, so nothing could pass an argument that starts with `-`; any number of dashes was accepted (`---name`, `-name`), and a long name matched a short one (`--v` for `-v`). [324]
- chosen (Go): A global option after the command name was an unknown option, and a parent command's option was refused after its subcommand. [325]
- chosen (Go): A required option given an empty value (`--name=`) counted as missing. [326]
- chosen (Go): `Run` given an empty list ran the process's own command line, so a caller that meant "no arguments" ran something else. [327]

**toolbox**
- fixed (Python, TypeScript, Go): `stuck()` listed every started call, also one another live program was running right now: two programs on one log raised false "a person has to look" alarms about each other's calls, and a repeatable call another live program was running was closed and asked ... [206]

**web-service**
- chosen (Python, TypeScript, Go): A part that failed to start left the service wrong. [328]
- fixed (Python, TypeScript): A part that failed to stop left the parts before it running: in both, a pipeline that failed to stop left the gateway serving, and TypeScript stayed `stopping` for good. [329]
- chosen (Go): `Start` while running started a second server on another port, and the first was never stopped. [330]
- fixed (Python, Go): Health did not follow the parts: Go called every part healthy whenever the service ran, so it was never degraded; Python asked only the gateway and called the rest healthy. [331]
- chosen (Python, TypeScript): A stopped service was `degraded` (Python) or `unhealthy` (TypeScript). [332]
- added (Python, TypeScript, Go): The service could not be given parts of its own (a database, a cache): only the built-in ones were started and stopped. [333]
- fixed (Go): The same fault as row 414, in this brick's own event bus: an unsubscribe function removed the subscription at the position it was added at, so once an earlier one was removed it removed another subscription, or none; and calling it twice removed a second one. [416]

### Level 6

**council**
- fixed (Python, TypeScript): Every member was evaluated twice: the task engine's results were thrown away (Python) or not found (TypeScript), and every member ran again, one by one. [334]
- fixed (Python, TypeScript): A score was not held between 0 and 1: an evaluator that gave 1.7 passed and raised the aggregate above 1. [335]
- fixed (TypeScript): A lone member whose evaluator threw rejected the whole evaluation (it threw again in the second run, outside any guard). [336]
- fixed (Python): The default thresholds were 0.5 for a member and 0.6 for the council. [337]
- fixed (Python): The feedback listed every member with PASS or FAIL. [338]
- chosen (Python): An async `evaluate_fn` was refused (the member's agent failed, so it scored 0). [339]
- chosen (Go): A weight of 0 counted as a weight of 1, so a dimension could not be left out of the final score. [340]
- fixed (Go): An evaluator that panicked took the process down. [341]
- chosen (Go): The scores came in a random order (from a map), and NaN went through the clamp into the final score. [342]
- added (Go): There was no verdict: no pass or fail for a dimension or for the council, and no thresholds. [343]
- chosen (TypeScript): The weights were matched to the scores by position, so a missing score moved every weight after it onto the wrong lens. [344]

**evolver**
- fixed (TypeScript): A variant with a builder override was never evaluated: any build that ran was given the lock threshold (0.8) as its score, whatever its quality, and the evaluator override was ignored. [354]
- fixed (TypeScript): A variant without a builder override was built by the given factory again: the control (the factory skips locked bricks), with the strategy's `maxRetries` and `lockThreshold` never applied. [355]
- fixed (TypeScript): `apply` gave an empty config (`lockThreshold` and `maxRetries` undefined), not the winning strategy. [356]
- fixed (TypeScript): A gap of exactly the threshold could win by float rounding: 0.8 − 0.7 is 0.10000000000000009, so at a threshold of 0.1 the variant won. [357]
- added (Python, Go): There was no A/B experiment as the spec has it, no `analyze` and no `apply`: the strategy with the best score won, by any margin. [358]
- fixed (Python): The default regression threshold was 0.05. [359]

**factory**
- fixed (Python, Go): A locked target was built again on every call (and by every build of all). [345]
- fixed (Python): A failed build was a normal result to the task engine, so the targets that depend on it were built on top of it. [346]
- fixed (TypeScript): `buildAll` built every level whatever happened below it. [347]
- fixed (Python, TypeScript, Go): `maxRetries` counted the tries, not the retries: 3 retries were 3 tries, and in Python and TypeScript `maxRetries` 0 meant no try at all, so a brick could never be built. [348]
- fixed (Go): The default lock score was 0.7. Now it is the spec's 0.8. **One existing Go test changed** (`TestNew_Defaults`). [349]
- added (Python): A target's validator could only say yes or no: there was no score and no lock threshold. [350]
- fixed (Go): `BuildAll` built levels 0 to 6 only, whatever levels it was given. [351]
- chosen (Go): `BuildLevel` gave its results in the order the builds ended in. [352]
- chosen (TypeScript): An evaluation that gave no score counted as 0.5. [353]
- fixed (Go): The same fault as row 414, in this brick's own event bus: an unsubscribe function removed the subscription at the position it was added at, so once an earlier one was removed it removed another subscription, or none; and calling it twice removed a second one. [415]
- chosen (TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [421]
- chosen (TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [435]

### Level 7

**federation**
- fixed (Python, Go): A second factory of the same name replaced the first. [373]
- fixed (Python, Go): A factory that declares no language got in (it could never be chosen). [374]
- added (Python, Go): There was no pool limit (`maxFactories`). [375]
- fixed (Python, Go): Under the load strategy a factory lost a point for each build and was left out once its score reached 0: after 10 builds in Python (20 in Go when it builds the level), even when it was the only factory that could build. [376]
- fixed (TypeScript): Under the load strategy the busiest factory lost up to 10 points, so a degraded one that builds the language but not the level scored below 0 and was left out from its second build on, even when it was the only one. [377]
- fixed (Python, TypeScript, Go): The domain strategy boosted nothing more than the capability strategy. [378]
- chosen (Go): The pool was a map: ties, `Factories` and the broadcast results came in a random order. [379]
- added (Python, Go): There was no `factories()` (Python had `factory_names`) and no `destroy()`. [380]
- chosen (Python, TypeScript, Go): The pool kept the caller's capabilities (Go: their lists), so changing them after `addFactory` changed the routing. [381]
- chosen (Go): `Route` chose the factory under a read lock and counted the build after letting it go, so two routes at once under the load strategy could both choose by the same count. [382]
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [423]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [437]
- spec corrected (spec): The spec named a third state, offline, "excluded from routing", and promised its count in `status()`; no operation puts a factory in it (decision 9). [496]

**genesis**
- chosen (Python, TypeScript, Go): A subsystem's primitives: TypeScript and Go listed one named twice twice; Python listed them in the order of a set, a different order on each run. [383]
- chosen (Python, Go): A gap's primitive was its first word, common or not ("the"), and as written ("Ledger"). [384]
- chosen (TypeScript): Two gaps that stand for the same primitive gave the factory that primitive twice. [385]
- chosen (Python, TypeScript, Go): A spec with no subsystem (only dots, or nothing longer than three letters) spawned a factory from an empty analysis. [386]
- added (Python): There was no spawn limit. Now `max_spawned`, 100 by default. [387]
- fixed (Go): The limit was looked at before the factory was made and the entry put in later without it, so spawns at once could pass the limit. [388]
- fixed (Python, Go): The domain name was not cleaned: any sign of the first sentence stayed in it. [389]
- added (Python, Go): There was no `destroy()`, and `spawn` took no analysis made before (Go: [390]
- fixed (Go): A FactoryBuilder that panicked gave an error but no `factory:failed` event. [391]
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [424]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [438]

**registry**
- fixed (Python, Go): A name with ":" got in, and in Go a level outside 0 to 7 too. [360]
- fixed (Python, TypeScript, Go): A primitive was made a dependent only of the entries already published, so one published before what it composes from was never a dependent; republishing an entry lost its dependents; a deprecated dependent still counted. [361]
- fixed (Python, TypeScript): `deprecate` left the search cache as it was, so a search asked before gave the deprecated entry again. [362]
- fixed (Python, Go): `resolve` with a language gave a deprecated entry. [363]
- fixed (Python, TypeScript, Go): The registry handed out its own entries: Python kept the caller's object and returned the stored one, TypeScript shared the tag and composition lists, Go returned its own pointers (from a search too). [364]
- chosen (Python, TypeScript, Go): A query word matched any part of a word: "id" matched "identity". [365]
- fixed (Python, TypeScript, Go): `checkBreaking` gave one change for each entry of that name and each dependent: a primitive in two languages reported every dependent twice. [366]
- chosen (Python): The dependents came in the order of a set, which changes from one run to the next. [367]
- chosen (Go): The catalog was a map: ties in a search, `List` and the entry `Resolve` found without a language came in random order. [368]
- added (Go): There was no `List`. Now there is, giving every live entry in catalog order. [369]
- fixed (Python): The search cache was never emptied. Now it is, past 1000 searches. [370]
- fixed (Go): A query was not cut at 1000 characters. Now it is. [371]
- chosen (Python, TypeScript, Go): `status` counted the dependents recorded at publish (wrong, as row 361 says, and with deprecated ones). [372]
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [422]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [436]

### Level 8

**discoverer**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [427]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [441]

**governor**
- fixed (Python): The cascade followed a change 10 steps deep by default, not the spec's 3, and gave the affected primitives in the order found, without their distance. [401]
- fixed (TypeScript): The cascade had no depth at all; a loop back to the changed primitive counted it as affected by its own change; a primitive in two ecosystems was affected twice; a primitive that does not exist gave an empty cascade. [402]
- added (Go): There was no cascade check, and a primitive did not say what it composes from. [403]
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [426]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [440]

**observer**
- fixed (Python, TypeScript): A pair was counted once for each time it came in a composition, so a primitive listed twice made a "pair" with itself (in Python a pair of one, on which code that read both names failed). [392]
- fixed (Go): A pattern's frequency was the number of ecosystems it was in, not of compositions; and a primitive was paired with each thing it composes from, as if that were composing them together. [393]
- fixed (Python, TypeScript, Go): The pattern threshold was 2 by default. Now the spec's 3. [394]
- chosen (Go): The patterns of the same frequency and the insights came in a random order, and the ecosystems were a map. [395]
- added (Python): A pattern did not say which ecosystems it is in. [396]
- fixed (Python, TypeScript, Go): Merge candidates were not frequent patterns: in Python two primitives with alike compositions, in TypeScript any pattern seen 3 times in 2 ecosystems whatever the threshold, in Go a primitive found in two ecosystems. [397]
- fixed (Python, TypeScript, Go): Deprecation candidates were not the little used: in Python a low score and no dependents, in TypeScript a low score, in Go a usage count at or under 5. [398]
- added (Python, Go): No score was looked at as an outlier. Now a score more than two standard deviations from the mean is an anomaly (Python) or an insight (Go), compared exactly (TypeScript's, in floating point, is now exact too). [399]
- fixed (TypeScript): Observing an ecosystem that was already observed was an error. [400]
- fixed (TypeScript): A test (insight generation, 10) passed `deprecationScoreThreshold`, the option renamed in the same change (row 398), so its setting was dropped without a word. [405]
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [425]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [439]
- added (Python, TypeScript, Go): The spec's names (decision 10): `observe`, `unobserve`, `patterns`, `insights` and `stop` did not all exist. [497]

### Level 9

**philosopher**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [428]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [442]

**synthesizer**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [429]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [443]

**transcender**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [430]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [444]

### Level 10

**empathy**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [431]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [445]

**mirror**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [433]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [447]

**narrative**
- chosen (Python, TypeScript): Its own list of handlers (on): an unsubscribe removed the first entry holding the same function. [432]
- chosen (Python, TypeScript): Its own emit called each listener with no guard: a listener that threw stopped the listeners after it, and the error came out of the call that emitted (for the agent, out of `run`; for the factory, out of `build`). [446]

### Language

**lunna**
- fixed (Python): The step budget counted evaluations, not what one evaluation built, so code an agent wrote could exhaust the machine in a few dozen steps, against lunna's promise ("it is safe to run code an agent wrote"): doubling a string 40 times ran 17 s and ended in ... [471]
- chosen (Python): Nine checks built their error message, with `show()` of the values, before testing the condition, so every `+`, `-`, `*`, `if`, `&&`, `||`, `!`, field read and call turned its operands into text even when nothing was wrong: a huge number failed there with ... [472]
- fixed (Python): A built-in given the wrong kind of value raised a Python error instead of a lunna one: 56 of 432 random calls with wrong kinds (`len(1.5)`, `map(true, 1)`, `keys(nothing)`, ...) ended in a Python traceback with no result, also under `--json`, and `try` could ... [474]
- fixed (Python): Code that ends where more is needed (cut off after `{`, as in `fold([1], {`) ran the parser past its last token: a Python IndexError and a traceback instead of a lunna error. [475]

**lunna (and nolo, which runs model-written bodies through it)**
- fixed (Python): A scope's link to the scope around it was the ordinary name `__parent__`, so lunna code could read the interpreter's scopes as a record (`keys(__parent__)` listed every name in reach) and, with `let __parent__ = ... in ...`, replace the link for the code it ... [473]

**lunna, nolo**
- fixed (Python): The wrapper of row 474 turned a Python error inside any built-in into "X cannot take ...", and nolo's `ask` and agents are built-ins: a fault in nolo's own code was reported as the caller's mistake ("score cannot take string"). [488]

**nolo**
- fixed (Python): An agent line whose allowed answers were not well-formed JSON (`returns ["a" "b"]`, or a list cut off by a stray quote) raised a Python JSONDecodeError out of the parser instead of the nolo error "the allowed answers must be a list of texts". 4,800 cut-off ... [476]
- fixed (Python): A lock file in a shape nolo did not write (a field missing, a number where a text belongs, a list where an object belongs) crashed `build`, `test`, `audit` and `pending` with a Python error in 10 different places: 51 of 720 damaged copies of the example lock ... [477]
- fixed (Python): A model reply naming a tool with arguments that are not a list (`{"tool": [478]
- fixed (Python): JSON from outside nolo was read without a bound on nesting: a model reply, an effect's printed result, a `resolve --done` result or `edit` operations nested thousands deep (`[[[[...]]]]`) ran Python past its recursion limit. [479]
- fixed (Python): One model reply with a lone surrogate (`{"tool": [484]
- fixed (Python): An agent or `ask` given text with a lone surrogate (here the model's answer to an `ask`) failed as "score cannot take string": its run key is the SHA-256 of JSON text encoded strictly as UTF-8, which has no form for a lone surrogate, and lunna's wrapper hid ... [486]
- fixed (Python): An effect whose payload held a lone surrogate could not be handed to its command (the input is written as UTF-8 text), and the example outbox could not write such a message. [487]
- fixed (Python): The lock file was put in place without being forced to the disk, though the code says the "started" record is on disk before an effect runs: after a power cut the record could be missing and the effect run a second time. [489]
