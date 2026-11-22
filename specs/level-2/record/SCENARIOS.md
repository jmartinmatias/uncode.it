# SCENARIOS: record
# ⚠️ HOLDOUT

The demo log, used below:
1. make("agent:support-1", "refund order 1042", "refunds-under-50", "2026-11-22T10:00:00Z", {amount: 12.5})
2. make("person:ana", "approve refund 1042", "four-eyes", "2026-11-22T10:05:00Z")
3. make("agent:support-1", "send refund 1042", "approved-refunds", "2026-11-22T10:05:00Z", {amount: 12.5})

## S1: The log checks out
- check(demo) is { ok: true, at: -1, reason: "" }; check of the empty log is ok

## S2: Receipt
- receipt(demo) is { count: 3, head: head(demo), from: "2026-11-22T10:00:00Z", to: "2026-11-22T10:05:00Z" }
- receipt of the empty log has count 0, the genesis head, and nothing for from and to

## S3: Badly formed records are refused
- empty who, what or rule; a rule that is not text
- when as "22/11/2026", "2026-11-22 10:00:00", "2026-11-22T10:00:00+01:00", with full-width digits, with a trailing newline, or as a number

## S4: Time cannot go backwards
- adding a record dated 09:59:59 to the demo log is an error; one dated 10:05:00 is accepted

## S5: Only records get in
- add(demo, "note"), add(demo, {who: "a"}), a record with a sixth field: all errors

## S6: add is pure
- the demo log still has 3 entries and the same head after an add; changing the caller's record afterwards does not change the log

## S7: Problems are found, and where
- entry 2's who changed to "person:eve": { ok: false, at: 1, reason: "broken link" }
- free text appended through the chain: { ok: false, at: 3, reason: "not a record" }
- a record dated 09:00:00 appended through the chain: { ok: false, at: 3, reason: "time goes backwards" }

## S8: Who did what
- by(demo, "who", "agent:support-1") has 2 records; by(demo, "rule", "four-eyes") is record 2; by(demo, "who", "nobody") is empty

## S9: A detail that cannot be hashed
- a function as detail is refused when the record is added

## S10: Shared vectors (the same in every language)
| What | Value |
|---|---|
| hash of record 1 | `4f8a66b2be788b97984439f4e17f0005c296cd207e19fb93e353914d2edd5193` |
| head of the demo log | `8daa09edd8120bdd7e668ad95b054e7928b0d8521c0f8d278567f5326a346d34` |
| hash of receipt(demo) | `5af59cef1042e9a9382a9fcf4e1b54a25d1eca12a17c182f3c776c80a8d96a49` |
