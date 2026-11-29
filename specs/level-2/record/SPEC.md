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
receipt(log)                          → { count, head, from, to }

Where:
  record: { who, what, rule, when, detail }   exactly these five fields
  who, what, rule: text, not empty            (who acted, what they did, the id of the rule that allowed it)
  when: UTC time as text, "2026-11-22T10:00:00Z"   (20 characters, this shape only)
  detail: any value level 0 hash accepts; nothing when not given
  log: a level 1 chain whose entries are records
```

## Behavior
- `make` returns the record or an error; it never returns a half-filled record.
- `add` refuses anything that is not a record ("record: not a record").
- `add` refuses a record dated before the last one in the log ("record: time goes backwards"). The same second is allowed.
- `add` returns a new log; the log and the record passed in are not changed.
- `check` reports the first problem and where: "broken link" (the chain's own check), "not a record"
  (an entry put in through the chain directly), "time goes backwards". When two problems exist, the earlier position wins; at the same position, "broken link".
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
(so every log made only with `add` holds only records, in time order), `record_add_refuses`,
`record_add_refuses_the_past`, `record_newest_is_latest`.

## Why It Exists
A chain says "nobody edited this". A record gives the entries a fixed meaning, so that the log
can be searched, summed up and compared across systems and languages.
