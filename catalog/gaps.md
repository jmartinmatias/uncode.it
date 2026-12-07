# Gaps the records show

Lists worked out from the repository, for whoever looks for something to do. The judgement about what matters is in [improving.md](improving.md). Written by `scripts/build_catalog.py`.

## No section of proved rules under its own name (0)

None.

## No comparison with the Lean definitions (55)

These are held by tests written by hand, not by random cases against the Lean definition.

[and](bricks/001-and.md) (L0), [apply](bricks/002-apply.md) (L0), [clone](bricks/003-clone.md) (L0), [compare](bricks/004-compare.md) (L0), [compose](bricks/005-compose.md) (L0), [constant](bricks/006-constant.md) (L0), [curry](bricks/007-curry.md) (L0), [equals](bricks/008-equals.md) (L0), [flip](bricks/009-flip.md) (L0), [identity](bricks/010-identity.md) (L0), [is-type](bricks/011-is-type.md) (L0), [noop](bricks/012-noop.md) (L0), [not](bricks/013-not.md) (L0), [nothing](bricks/014-nothing.md) (L0), [or](bricks/015-or.md) (L0), [pair](bricks/016-pair.md) (L0), [partial](bricks/017-partial.md) (L0), [debounce](bricks/018-debounce.md) (L1), [defer](bricks/019-defer.md) (L1), [fallback](bricks/020-fallback.md) (L1), [filter](bricks/021-filter.md) (L1), [guard](bricks/022-guard.md) (L1), [if-then](bricks/023-if-then.md) (L1), [join](bricks/024-join.md) (L1), [loop](bricks/025-loop.md) (L1), [map](bricks/026-map.md) (L1), [memo](bricks/027-memo.md) (L1), [merge](bricks/028-merge.md) (L1), [pipe](bricks/029-pipe.md) (L1), [race](bricks/030-race.md) (L1), [reduce](bricks/031-reduce.md) (L1), [retry](bricks/032-retry.md) (L1), [select](bricks/033-select.md) (L1), [split](bricks/034-split.md) (L1), [tap](bricks/035-tap.md) (L1), [throttle](bricks/036-throttle.md) (L1), [timeout](bricks/037-timeout.md) (L1), [try-catch](bricks/038-try-catch.md) (L1), [batch](bricks/039-batch.md) (L2), [circuit-breaker](bricks/040-circuit-breaker.md) (L2), [emitter](bricks/041-emitter.md) (L2), [fetcher](bricks/042-fetcher.md) (L2), [iterator](bricks/043-iterator.md) (L2), [lens](bricks/044-lens.md) (L2), [list](bricks/045-list.md) (L2), [matcher](bricks/046-matcher.md) (L2), [option](bricks/047-option.md) (L2), [pool](bricks/048-pool.md) (L2), [result](bricks/049-result.md) (L2), [scheduler](bricks/050-scheduler.md) (L2), [stream](bricks/051-stream.md) (L2), [transformer](bricks/052-transformer.md) (L2), [validator](bricks/053-validator.md) (L2), [converge](bricks/089-converge.md) (L0), [chain](bricks/091-chain.md) (L1)

## Not in all six forms (0)

None.

## Imports nothing and is imported by nothing (55)

Either a true leaf or a brick whose use by others is written by hand in place of an import.

[and](bricks/001-and.md) (L0), [apply](bricks/002-apply.md) (L0), [clone](bricks/003-clone.md) (L0), [compare](bricks/004-compare.md) (L0), [compose](bricks/005-compose.md) (L0), [constant](bricks/006-constant.md) (L0), [converge](bricks/089-converge.md) (L0), [curry](bricks/007-curry.md) (L0), [equals](bricks/008-equals.md) (L0), [flip](bricks/009-flip.md) (L0), [identity](bricks/010-identity.md) (L0), [is-type](bricks/011-is-type.md) (L0), [noop](bricks/012-noop.md) (L0), [not](bricks/013-not.md) (L0), [nothing](bricks/014-nothing.md) (L0), [or](bricks/015-or.md) (L0), [pair](bricks/016-pair.md) (L0), [partial](bricks/017-partial.md) (L0), [debounce](bricks/018-debounce.md) (L1), [defer](bricks/019-defer.md) (L1), [fallback](bricks/020-fallback.md) (L1), [filter](bricks/021-filter.md) (L1), [guard](bricks/022-guard.md) (L1), [if-then](bricks/023-if-then.md) (L1), [join](bricks/024-join.md) (L1), [loop](bricks/025-loop.md) (L1), [map](bricks/026-map.md) (L1), [memo](bricks/027-memo.md) (L1), [merge](bricks/028-merge.md) (L1), [pipe](bricks/029-pipe.md) (L1), [race](bricks/030-race.md) (L1), [reduce](bricks/031-reduce.md) (L1), [select](bricks/033-select.md) (L1), [split](bricks/034-split.md) (L1), [tap](bricks/035-tap.md) (L1), [throttle](bricks/036-throttle.md) (L1), [try-catch](bricks/038-try-catch.md) (L1), [batch](bricks/039-batch.md) (L2), [iterator](bricks/043-iterator.md) (L2), [list](bricks/045-list.md) (L2), [matcher](bricks/046-matcher.md) (L2), [pool](bricks/048-pool.md) (L2), [scheduler](bricks/050-scheduler.md) (L2), [stream](bricks/051-stream.md) (L2), [transformer](bricks/052-transformer.md) (L2), [registry](bricks/079-registry.md) (L7), [discoverer](bricks/080-discoverer.md) (L8), [governor](bricks/081-governor.md) (L8), [observer](bricks/082-observer.md) (L8), [philosopher](bricks/083-philosopher.md) (L9), [synthesizer](bricks/084-synthesizer.md) (L9), [transcender](bricks/085-transcender.md) (L9), [empathy](bricks/086-empathy.md) (L10), [mirror](bricks/087-mirror.md) (L10), [narrative](bricks/088-narrative.md) (L10)

## Most faults found

Where review has found the most; a high number means much was looked at, not that the brick is worse.

- [keeper](bricks/095-keeper.md) (L4): 28 rows
- [auth-system](bricks/065-auth-system.md) (L4): 23 rows
- [narrative](bricks/088-narrative.md) (L10): 21 rows
- [philosopher](bricks/083-philosopher.md) (L9): 20 rows
- [empathy](bricks/086-empathy.md) (L10): 18 rows
- [mirror](bricks/087-mirror.md) (L10): 18 rows
- [api-gateway](bricks/064-api-gateway.md) (L4): 17 rows
- [event-bus](bricks/068-event-bus.md) (L4): 16 rows
- [registry](bricks/079-registry.md) (L7): 16 rows
- [governor](bricks/081-governor.md) (L8): 15 rows
- [synthesizer](bricks/084-synthesizer.md) (L9): 15 rows
- [worker](bricks/063-worker.md) (L3): 14 rows
- [cli-tool](bricks/072-cli-tool.md) (L5): 14 rows
- [transcender](bricks/085-transcender.md) (L9): 14 rows
- [bug-detector](bricks/066-bug-detector.md) (L4): 13 rows

## Still open, from the changelog

- Storage, after the fixes of rows 649 to 654: when a folder sync fails the error is raised once, and a later `ingest` of the same slip removes it without the folder ever having been synced; the rule for Windows has never been run on Windows; a keygen killed between its steps can leave a temporary file holding the secret; the Python command line of the keeper does not print the slips `ingest` skipped.
- Depth of values, after rows 655 to 660: Python's hash still recurses, so a caller that is itself some 580 frames deep gets a RecursionError at the limit; Rust's plain value is freed recursively, and its tests stop at 1001 levels; inside the comparison scripts lunna answers values up to 12 deep and skips the deep record cases (its own tests hold 200 and 198).
- Record, seen on 7 Dec 2026 and left by the owner's word: a surrogate pair held as two code points in a Python string is one character to hash and invalid to record. It is in the spec.
- The window brick (count events in the last N seconds) was considered and dropped on 7 Dec 2026: only the gateway would use it, since the login lockout is another rule and the circuit-breaker was left alone. The gateway and the circuit-breaker each keep their own window.
- Decision 2, the long log: a keeper that continues in a new file once its log is long (choice B). Not started; it adds to the keeper and its three checkers and changes nothing that works today.
- Decision 11 is done: levels 8, 9 and 10 have one design each, specs written to the code and the clear rules proved (rows 533 to 644). The files under `implementations/reasoning/level-10/` still describe the earlier ideas of mirror and narrative.
- Governor: each language keeps a part of its own beside the common one (TypeScript: factories, weights, detected conflicts, structural audit; Go: policies and actions; Python: impact). Those parts are described in the spec and neither proved nor compared.
- Governor, seen and left: TypeScript's `status().audits` stops at 50; Go's `PolicyRequireTag` is checked by nothing and `Approve` and `Promote` keep nothing; Python's `auto_deprecate_on_cascade` and `conflict_resolution_strategy` are read by nothing; rule audit reports are kept without limit.
- Decision 4, held for the owner: the recommended default was to make Python's `Nothing` count as true again. That undoes row 208, which was made to match row 199 (`Err` counts as false), the owner's own earlier word, and brings back `if cache.get(key):` reading a miss as a hit. Not applied without a second yes. The review of 6 Dec also recommends leaving it as it is.
- Gate: a request is not signed, so with keys the gate proves who approved and not who asked (row 514 states it; the code is unchanged). Signing requests changes the log format and needs the owner's word.
- Gate: a later passing check replaces an earlier failed one (row 514 states it; unchanged).
- Bug-detector: a manual check while the circuit is open is not counted as the one trial. The Lean definition says otherwise on purpose and must change first.
- Registry, found on 7 Dec 2026 by its first use outside its tests (`examples/catalog-on-registry/`), not changed, waiting for the owner: `publish` takes levels 0 to 7 only, so the registry cannot hold the 9 bricks of levels 8 to 10 (the limit is a proved rule and the Lean definition must change first); every word of a query counts the same, so "that" and "a" bring in unrelated bricks; a brick's own name weighs no more than a word of a description; there is no field for a number, a day or a family.
- Registry: a search word does not match the start of a longer word (row 529). The Lean definition tests whole words and must change first.
- Chain (level 1): `append` copies the log, so building a log of n entries still costs time growing with n squared, though row 522 removed the larger cost above it.
- Keeper: lock files and leftover temporary files written by 0.1.0 are handled the old way and such leftovers are never swept; a number beyond ±(2^53-1), 1e300 included, is now refused where Python alone used to write it (row 517).
