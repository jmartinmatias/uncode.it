# SPEC: record

## Purpose
A decision record: who did what, under which rule, and when, kept in a level 1 chain. The log
an auditor reads to answer "what did the agent do, what allowed it, and has anyone changed the
answer since".

## Interface (pseudocode)
```
make(who, what, rule, when, detail?)  → record            (error when badly formed)
is_record(x)                          → boolean
is_when(x)                            → boolean
add(log, record)                      → log               (a new log; error when refused)
check(log)                            → { ok, at, reason }
by(log, field, value)                 → list of records
receipt(log)                          → { count, head, from, to }   (and `records` when some entries are not records)

Where:
  record: { who, what, rule, when, detail }   exactly these five fields
  who, what, rule: text, not empty            (who acted, what they did, the id of the rule that allowed it)
  every text in a record, the keys and texts inside detail included, is valid Unicode
  when: UTC time as text, "2026-11-22T10:00:00Z"   (20 characters, this shape only)
  detail: any value level 0 hash accepts, nested at most 198 lists and objects deep; nothing when not given
  log: a level 1 chain whose entries are records
```

## Behavior
- `make` returns the record or an error; it never returns a half-filled record.
- `add` refuses anything that is not a record ("record: not a record").
- `add` refuses a record dated before the last one in the log ("record: time goes backwards"). The same second is allowed.
- `add` returns a new log; the log and the record passed in are not changed.
- `check` reports the first problem and where: "broken link" (the chain's own check), "not a record"
  (an entry put in through the chain directly), "time goes backwards". When two problems exist, the earlier position wins; at the same position, "broken link".
- `check(log, known)` (Python, TypeScript and Go, 25 Dec 2026) takes how many records at the start the
  caller has checked already, as the chain's `first_broken` does. They are not checked again, and the
  time goes on from the last of them.
- `by` compares by content, as level 0 hash does.
- `receipt` is what to hand to a third party: the count, the first and last times, and the head.
  `from` and `to` are nothing for an empty log.
- The same records give the same record hash, head and receipt hash in every language.
- **A log that holds entries that are not records** (put in through the chain directly; `check`
  reports the first): `by` gives records only, "the last one" that `add` compares with is the
  last *record*, and `receipt`'s `from` and `to` are the times of the first and last records,
  nothing when the log has none. `count` is still every entry. (Chosen 29 Nov 2026, where this
  spec was silent: on such a log Python crashed, TypeScript read a time out of whatever was there,
  Go and Rust took the first or last entry only and so lost every time behind one non-record, and
  lunna stopped with an error. `scripts/record_diff.py` found it; it runs the three on random logs.)

- **`receipt` says how many entries are records** when some are not: such a log's receipt has one
  more field, `records`. `count` stays every entry. A log of records only has no `records` field, so
  its receipt, and the hash of its receipt, are what they were. (6 Dec 2026: the receipt of a log
  with entries slipped in through the chain looked like any other. In Go and Rust, where the receipt
  is a struct, the field is always there and is left out of the plain data when it equals `count`.)
- **`add` finds "the last record" by walking back from the end of the log** and stopping at the
  first record. (6 Dec 2026: since 29 Nov, Python and TypeScript put the whole log through
  `is_record` on every `add`, so building a log took time that grew with the square of its length:
  4000 adds took 7 seconds in Python. Go and Rust already walked back. lunna reads a list from the
  front only and cannot. `receipt` and `by` read the whole log, as they must. The level 1 chain
  still copies the log on every append; that cost is the chain's.)
- **Text that is not valid Unicode is refused when a record is made.** In Python, TypeScript and
  lunna that is a lone surrogate (half of a pair) anywhere in `who`, `what`, `rule`, `when`, or in
  any text or key inside `detail`, however deep; in Go, a string that is not valid UTF-8 (a Rust
  string is always valid). `make` gives an error that starts "record:" and says the text is not
  valid Unicode; `is_record` says false for such a value, so `add` refuses it ("record: not a
  record") and `check` reports it ("not a record"). (Chosen 6 Dec 2026. Level 0 hash reads such
  text as U+FFFD, a rule of 29 Nov that it keeps so that old logs still verify. Under that rule two
  different texts seal alike, so one could be put in place of the other and `check` said ok; and
  Go's JSON reader rewrites such text, so one log got two verdicts.) A log written before this rule
  that holds such a record now fails `check` at that entry with "not a record".

- **Detail nested deeper than 198 lists and objects is refused when a record is made**
  (`MAX_DETAIL_DEPTH`; depth as the level 0 brick `valid-text` counts it: a text under 198 lists is
  198 deep, an empty list under 198 lists is 199). `make` gives "record: detail nested deeper than
  198 lists and objects cannot be recorded"; this is said before the text is looked at, so detail
  that is both too deep and holds text that is not valid gets this error. `is_record` says false
  for such a value, so `add` refuses it ("record: not a record"), `check` reports it, and `by` and
  `receipt` do not count it. Detail that holds itself is too deep. 198 is the 200 of `valid-text`
  and `hash` less two: a record is sealed as a list of the seal before it and the record, and the
  record is an object that holds its detail (`valid_text_wrapped_twice_fits`). So a record that is
  accepted can always be sealed, checked and searched, in every language. (Chosen 7 Dec 2026. Until
  then Go looked 1000 levels down and accepted text that is not valid below that, where TypeScript
  refused it; Python stopped with a bare RecursionError on valid detail about 490 lists deep; and
  in Go detail that holds itself passed `Make`, and `Add` then ended the process with a stack
  overflow. Within the limit the check of the text is complete: `valid_text_value_checked_exact_within`,
  `valid_text_value_checked_cannot_miss`. `scripts/record_diff.py` runs the five languages on
  records with detail 197 to 1001 deep.) The keeper (level 4) is stricter and was already: it takes
  a caller's data up to 100 deep.

## What it does not do
- **It does not read the clock.** The caller passes `when`, taken from the level −1 clock. This
  keeps the brick pure and lets lunna, which has no clock, run it. A caller can therefore lie
  about the time, except that it cannot date a record before the previous one.
- **It checks the shape of the time, not the calendar.** "2026-99-99T99:99:99Z" passes.
- **It does not check that `who` is who they say, or that `rule` exists or allowed the action.**
  Proving who wrote a record is signing (level −1, contract 12); checking the rule and requiring
  an approval are the next bricks up.
- **A cut tail** still checks out, as for any chain: keep the receipt elsewhere.

## Proofs
`proofs/lean/Uncode/Level2.lean`: `record_empty_good`, `record_add_appends`, `record_add_keeps_good`
(so every log made only with `add` holds only records, in time order), `record_add_accepts`,
`record_add_refuses`,
`record_add_refuses_the_past`, `record_newest_is_latest`.

## Why It Exists
A chain says "nobody edited this". A record gives the entries a fixed meaning, so that the log
can be searched, summed up and compared across systems and languages.
