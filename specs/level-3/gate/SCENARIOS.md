# SCENARIOS: gate
# ⚠️ HOLDOUT

Rules used below:
- "refunds-under-50": no approval
- "refunds-over-50": approval by "person:ana" or "person:ben"
- "delete-account": approval by anyone else

The story, five steps:
1. request by "agent:support-1": "refund order 1042", rule "refunds-under-50", 2026-11-22T10:00:00Z, data {amount: 12.5}
2. done, 10:00:01
3. request by "agent:support-1": "refund order 1043", rule "refunds-over-50", 10:01:00, data {amount: 80}
4. approve by "person:ana", 10:05:00
5. done, 10:05:01

## S1: Statuses along the way
- the small request: allowed after step 1, done after step 2
- the large request: waiting after 3, allowed after 4, done after 5; an id nobody issued: unknown

## S2: The whole log passes the audit
- audit(rules, log after 5) is { ok: true, at: -1, reason: "" }

## S3: Waiting means it cannot run
- done on the large request after step 3: "gate: not allowed"

## S4: Four eyes
- the agent approving its own large request: "gate: self approval"
- "person:eve" approving it: "gate: not an approver"
- under "delete-account", "person:eve" may approve, the requester may not

## S5: A denial is final
- after deny by "person:ben": status denied; done: "gate: not allowed"; approve: "gate: already decided"

## S6: Once
- done twice: "gate: not allowed"; a second approval: "gate: already decided"

## S7: Unknown things
- a request under "made-up-rule": "gate: unknown rule"; approving an id nobody issued: "gate: no such request"
- approving the small request: "gate: no approval needed"

## S8: The audit finds what went around the gate
Each entry below is added with the record brick directly, not through the gate:
- a done for the waiting large request: { ok: false, at: 3, reason: "not allowed" }
- an approval of it by the agent itself: at 3, "self approval"
- after step 4, a done written by "person:eve": at 4, "wrong actor"
- after step 5, a plain record with no kind: at 5, "not a gate record"
- step 4's approver edited to "person:ben": at 3, "broken link"

## S9: Audit against other rules
- with "refunds-over-50" approvable only by "person:ben", the same log fails at 3, "not an approver"

## S10: A bad log is not built on
- with free text appended through the chain, request and status both fail: "gate: the log does not check out"

## S11: Shared vectors (the same in every language)
| What | Value |
|---|---|
| id of the large request (head after step 3) | `38e7b62611f954362340a647867974ff795a649109b0a707194483be7ac10898` |
| head after step 5 | `4e139733498607a455f33d558511f1a1ba323b8a644c81357a4c01a017d3864f` |

## S12: Signed approvals
Rules: "wire-transfer": approval by "person:ana" or "person:ben", keys { "person:ana": RFC 8032 public key 1 }.
Request by "agent:pay-1": "wire 9000 to ACME", 2026-11-22T10:00:00Z, data {amount: 9000}. Ana signs her approval at 10:05:00 with RFC 8032 secret key 1 (a published test key).
- with her signature: allowed; after done at 10:05:01 the audit passes
- with no signature, or an empty one: "gate: bad signature"
- with her signature of a denial used as an approval: "gate: bad signature"; used as a denial: denied
- with her approval signature but another time: "gate: bad signature"
- "person:ben", on the list but with no key: "gate: no key for approver"
- her signature offered for a second, identical-looking request: "gate: bad signature"
- audit with a different public key listed for ana: { ok: false, at: 1, reason: "bad signature" }
- an unsigned approval record added around the gate: audit fails at 1, "bad signature"

| What | Value |
|---|---|
| request id | `6f21277d2e49547860a93afb92c53e1643a8c980620893855db4f2e28381a059` |
| ana's approval signature | `a6836100ff1a95f867dda3c40023fb2415d1d7926c1201444394b23d51fe55b6a9259d6a77af7a227536110ff4243891089a3eeb1f60e0c0bf0647d5be2e130c` |
| ana's denial signature | `5cc91a699c5a08cd6b4e1d65a367ad5034ac9e76915b1db6862eb975c2b605be895845344e368a006187f2a9273baf346126adaec893ee75bd77986c712c8807` |
| head after done | `cc8baa5187f197c76e4027343830fb1250d3c7c5c203d9c7f24a539bc6dc7e38` |

## S13: Two approvers
Rules: "wire-over-10000": approval by "person:ana", "person:ben" or "person:cho", needs 2.
Request by "agent:pay-1": "wire 25000 to ACME", 2026-11-22T10:00:00Z, data {amount: 25000}.
Ana approves at 10:05:00, ben at 10:06:00, done at 10:06:01.
- after ana: waiting, approvals is ["person:ana"]; done is "gate: not allowed"
- ana again: "gate: already approved by this person"
- after ben: allowed, approvals is ["person:ana", "person:ben"]; cho after that: "gate: already decided"
- cho denies after ana approved: denied; ben can no longer approve ("gate: already decided")
- a rule listing "person:ana" and the requester, needs 2: the request is "gate: rule asks for more approvers than it lists"
- audit of the finished log against the same rule with needs 3: { ok: false, at: 3, reason: "not allowed" }
- needs of 0, 1, a negative number, a fraction or text means 1

| What | Value |
|---|---|
| request id | `364223e09513d6fdb68c5c23dfcff1db35308b5eac3960a3c9edad01985bac3d` |
| head after done | `b1c5ea8b3ec321a90c946c468ff7d2197a20c053a6166fc86454b4f926b03f1a` |

## S14: Acting on the outside world
Rules: "send-email": no approval; "wire": approval by "person:ana".
Request by "agent:mail-1": "email customer 7", rule "send-email", 2026-11-22T10:00:00Z, data {to: "c7"}.
Then start at 10:00:01, and either done at 10:00:02 with result {sent: true, id: "m-1"}, or fail at 10:00:05 with reason "timed out: outcome unknown".
- statuses: allowed, started, then done or failed; the audit passes on each
- start a second time, after done, or after a failure: "gate: not allowed"
- done after a failure: "gate: not allowed"; fail twice, fail before start, fail after done: "gate: not started"
- start while the request waits for approval, or after a denial: "gate: not allowed"; after the approval: started
- a second start added around the gate: audit fails at 3, "not allowed"; a start by another actor: "wrong actor"

| What | Value |
|---|---|
| request id | `84c77e46d73d3e4c19589d381b0cbff6ba90b90fb5185093cd8305841cbbd54b` |
| head after done with the result | `4322ac71ed0cea19a113611a1c326d600fc8b9be3c2fc014e7a1a888c65f0bab` |
| head after the failure | `3c8716298cca775530210772a78ee1feb32c5a2416c9341c51afcb1349b8d4a7` |

## S15: Listing requests
Rules: "wire-over-10000" as in S13, and "lookups": no approval.
Request the wire at 10:00:00; ana approves at 10:05:00; request "look up INV-7" under "lookups" at 10:05:30 with no data; start it at 10:05:31.
- requests gives two entries, in that order: the first waiting with approvals ["person:ana"], the second started with none; checked is nothing for both
- the hash of that list is `44e88d951d3868d3d41518de23beecd8bc9e7e2cfb4212af62093ca5a1d50a75`
- requests of the empty log is the empty list; requests of a log that does not pass the audit is an error

## S16: Checks
Rules: "close-checked": approval by "person:ana", check by "person:ana", keys { "person:ana": RFC 8032 public key 1 }; "tidy": check only.
Request by "agent:wo-1": "close: push the commits", rule "close-checked", 2026-11-22T10:00:00Z, data {check: "git status"}.
Ana records a failed check at 10:01:00 with evidence {exit: 1, output: "13 lines"}, a passing one at 10:02:00 with {exit: 0, output: "0 lines"}, and approves at 10:03:00, each signed.
- checked reads nothing, then false, then true; the request waits after the passing check and is allowed after the approval
- an approval before any check, or after the failed one: "gate: not checked"; a denial is accepted without a check
- a check by the requester: "gate: self check"; by "person:eve": "gate: not a checker"; unsigned: "gate: bad signature"
- the signature of the failed check offered with passed true, or the passing signature with other evidence or another time: "gate: bad signature"
- under "tidy": the request waits; a failed check leaves it waiting; a passing check by "person:bob" allows it; a further check: "gate: already decided"
- a check under a rule without one: "gate: no check needed"
- an approval added around the gate before the check passed: audit fails at 2, "not checked"

| What | Value |
|---|---|
| request id | `d11045c8647814bd45d5105b50b74296c55b07c7054bcf1e482ee291f30f502f` |
| signature of the failed check | `25c4190e3b830e950495bf6be96f56c4149732467a6e69bf677f80e34f28792c5ddddafe85861a3d95a8c8568b08f939f5b2cd8cab0dac5336abae6b7799b40a` |
| signature of the passing check | `4179b49060deaa0378dc456e3ede13a1a0ccf975b1b53d784ed368473b1b623ff95de12839f3cf87df147ef10ac47cb7aba1b62ff0acb282fcdc551ff1599909` |
| head after the approval | `1a2eb407f6a26f55f2f070ae0dcc7ab0fdfc9fc98fc827176026360e2768bb5e` |
| head of the "tidy" log after bob's passing check at 10:01:00 | `d769d983dcc469bb08cf6561f9507b2ed901cac3fad8e6012b794d49be82f5cb` |

## S17: A rule names its log (25 Dec 2026)
Rules "2026": "money": approval by "person:ana", keys { "person:ana": public key of the secret `22` 32 times }, askers { "agent:a": public key of the secret `11` 32 times }, stamped, log "payments-2026". Rules "2027": the same with log "payments-2027". The keys are test keys, used nowhere else.
Request by "agent:a": "pay", rule "money", 2026-12-25T00:00:00Z, data {n: 1}, signed for the first place of the log. Ana approves at 00:00:01, signed. "A copy" below has every seal right.
- under the rules "2026": waiting, then allowed; the audit passes
- a copy of the request alone, or of both records, in a new log under the rules "2027": { ok: false, at: 0, reason: "rule does not match its stamp" }
- a copy of both after an unsigned record of another rule, under the rules "2027": at 1, "rule does not match its stamp"
- a copy with the stamp of the "2027" rule written into the request: at 0, "bad signature"
- the same with no askers on either rule: with ana's approval pointed at the new id, at 1, "bad signature"; with it left as it was, at 1, "no such request"
- the log judged by the same rule without a name, or a log asked under the rule without a name judged by the rules "2026": at 0, "rule does not match its stamp"
- a request under "money" when another rule of the same table has log "payments-2027": "gate: rules name more than one log"; beside a rule that names no log: accepted
- that table when "money" also needs 2 approvals of the one person it lists: "gate: rule asks for more approvers than it lists"
- log "", a number, true, a list or a table, a text with a lone surrogate or U+FFFD, or a log on a rule that is not stamped: "gate: rule is not well formed"; log null is the same as no log. A rule typed in Go holds "" for no log, so there "" is refused where a rules file is read
- a remark "Log" on "money", beside its log or without one: it names nothing, and the stamp is the one without the remark
- the known limit: a copy of both records in a new log under the rules "2026" passes the audit and is allowed, with the same id. Its head is the head of the log after the approval, `5a92c96d…`; only once the log has gone on does a head kept elsewhere tell the two apart
- the known limit: on a rule with neither askers nor keys, or with keys and no approval and no check, a copy with the stamp of the "2027" rule written in passes under the rules "2027"

| What | Value |
|---|---|
| stamp of "money" in the rules "2026" | `c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8` |
| stamp of "money" in the rules "2027" | `593262f80026c4f1a8ad58cf8f8e4c7b8eccc4f3c31d94708e116c2c9aba28ba` |
| stamp of the same rule with no log | `af9ed3a35358a400819b09b476d64cdc56b995902f570d4f72b99b79e6518f3f` |
| the asker's signature | `5d2e20f280d2db86aa300d2571149e14e1d8cecb8b62f8c67b36b42d204224fc3b18f9e05dcc35bd3be9459060c7c9fd8c906f97b00575250f135c45bc80c401` |
| request id | `7d99112fd98a4e3a03291681ab88b05be7ffc2db6f5665217344c2bc8d6a8b64` |
| ana's approval signature | `f7fa48eaaebe446406ea20ab63a82855154cea9ca37edf3a41120fc3f217c300124ab98654ea7f2a8d206494b77ad9cbdfd2fa39c0db1e61c63980776c3ded0b` |
| head after the approval | `5a92c96d686a0d7dad00b369029980ffbab297d57f5d3bd936029ea080d5b1de` |

## S18: A yes that ends, and a no that takes a yes back (27 Dec 2026)
Rules "wire-transfer" and the request of S12. Ana says yes at 10:05:00, good until 10:09:00, signed with the end as the sixth part.
- start at 10:09:00: started; done at 11:00:00: the audit passes
- start or done at 10:09:01: "gate: not allowed"; a start at that time added around the gate: audit fails at 2, "not allowed"
- her signature without the end, offered with one, or this one offered with no end or another: "gate: bad signature"

Rules: "two": approval by "person:ana" or "person:ben", needs 2; "one": approval by anyone.
Request by "agent:pay-1": "wire 25000 to ACME", rule "two", 10:00:00, data {amount: 25000}. At 10:05:00 ana says yes without an end, and ben says yes until 10:09:00.
- requests, as at the last record and as at 10:09:00: allowed, until [null, 10:09:00]; as at 10:09:01: waiting, approvals ["person:ana"], no until
- ben again at 10:09:00: "gate: already decided"; at 10:09:01 he may, and the request is allowed; ana again at 10:09:01: "gate: already approved by this person"
- an approval record with until "", "tomorrow", "2026-11-22", "2026-11-22T10:09:00z", 7, true, a list or a table: audit fails at 1, "not a gate record"; null is no end; on a denial it is not read
- a new file with a carry record for this request answers the same; with `until` empty, one short, one long, all null, holding text that is no time, a number, or a table: "carry record is not well formed"
- a request under "one" that ana approved: a no by ana or by ben makes it denied, and nothing starts; after the start: "gate: already decided"; by the requester: "gate: self approval"

| What | Value |
|---|---|
| ana's signature with the end | `c50c073f41203c394d2992b0138593bfa99eb66150643a998465556729865caff58293bb39aaff2d53f40de28771b7f0f22be96af5728e80fb52dbe409b43209` |
| head after her yes | `a42dfc953b71046af7c4aed977d4fda4568887e527be9d76241b0fd6ae3d146f` |
| head after the start at 10:09:00 | `069dd6a943fdf72906ac25ca745f5624c30e5d217f1155981fb1569484ee5690` |
| head after the two yeses under "two" | `6923c24145f1305c602e101deaadfb5f8fe00beb6af6088963347be539bb273d` |
| head of the new file that carries that request (file 1, written at 10:09:00, `ended` empty) | `b6e6a21b1eb50a8405806de5c0a1c3e00558ef4f082c5d561e688a7a80ecf8a0` |
