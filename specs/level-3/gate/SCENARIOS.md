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
