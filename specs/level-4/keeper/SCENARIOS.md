# SCENARIOS: keeper
# ⚠️ HOLDOUT

Rules (`fixture-rules.json`): "notes": no approval; "wires": approval by "person:ana", whose key is
RFC 8032 public key 1 (a published test key).

The story, with times 2026-11-22T10:00:00Z to 10:00:03Z:
1. request by "agent:a": "write a note", rule "notes", data {text: "hi"}
2. act on it; the effect returns {written: "hi"}
3. request by "agent:a": "wire 9000", rule "wires", data {amount: 9000}
4. ana approves, signed with RFC 8032 secret key 1

## S1: The shared file
- after the story the file equals `fixture-log.json`, whichever language wrote it

## S2: A log from another language is continued
- load `fixture-log.json`: the audit passes; one request is pending, allowed, approved by ana
- act on it at 10:00:04 with an effect that returns {sent: 9000}: the head is the one in `fixture-head-after-act.txt`

## S3: Init never starts a log over
- init on an existing file is refused

## S4: Act runs the effect once
- inside the effect the request already reads "started"
- a second act on the same request: "done, not allowed"; the effect ran once

## S5: Failure
- an effect that fails with "disk full": act returns { ok: false, reason: "disk full" }; the request is failed; a later act is refused

## S6: Interrupted
- the process dies inside the effect: the request stays started
- act again: "it will not be run again"; the effect does not run
- resolve by "person:ops" as done: the request is done; resolving again is refused

## S7: Waiting, denied, keys
- act on a waiting request: "waiting, not allowed"
- approve with no key, or another key: "bad signature"; with text that is not a key: "not a signing key"
- deny with ana's key: denied; act: "denied, not allowed"

## S8: A refused change saves nothing
- a request under an unknown rule leaves the file byte for byte as it was, and no lock file

## S9: The clock
- a record asked for at 09:00:00 after one at 10:00:09 is dated 10:00:09

## S10: Tampering
- an edited entry: the audit says "broken link"; a cut log, or a changed head: "cut"; no function writes to it
- a file that is not JSON, or not a log: the audit fails

## S11: Writers
- four writers adding 15 requests each: 60 records, and the audit passes
- a lock file left behind: update gives up after its wait and says so; the lock is still there

## S12: Checks
Rules (`fixture-check-rules.json`): "closes": approval and check by "person:ana", with her key.
Request by "agent:a": "close a task", data {check: "exit 0"}, at 10:00:00.
- approve before any check: "not checked"
- check by ana at 10:00:01 returning (true, {command: "exit 0", exit: 0}), signed: checked is true, the request still waits
- approve at 10:00:02, signed: allowed; the head is the one in `fixture-check-head.txt`, in every language
- a check that returns false: checked is false and an approval is refused until a later check passes
- a check by the requester, by someone not named, unsigned, or with another key is refused, and nothing is written

## S13: run_command (Python)
- "echo hello; exit 0" passes: exit 0, output tail "hello", a 64-character fingerprint of the output
- "echo no >&2; exit 3" fails: exit 3, output tail "no"
- "sleep 5" with a timeout of 0.3 s fails: exit −1
- the command runs in the folder given

## S14: Slips
`fixture-inbox` holds two slips, written at 10:00:00 and 10:00:01: "agent:a" asks "write a note" under "notes" with data {text: "hi"}; "agent:b" asks "wire 9000" under "wires" with data {amount: 9000}.
- every language writes the same two file names for these two slips
- ingest at 10:00:05 into an empty log: two requests, taken in name order, the inbox is empty, and the head is the one in `fixture-slips-head.txt`
- each request's data is {slip, asked_at, payload}; the note is allowed, the wire waits
- the same slip submitted twice is one file; after it was taken in, submitting it again and ingesting adds nothing ("known")
- twenty slips from four parties are twenty files
- refused, each renamed with its reason, while good slips still go in: a slip under an unknown rule, a slip whose content was changed after it was written, a file that is not a slip, a slip `accept` gives a reason for
- other files in the inbox are left alone; refused slips are not tried again
- submit without who, what or rule, or with data that is not plain data: an error
- ingest into a log that cannot be read or was cut: an error, and the slips stay where they are

## S15: A rules file that gives a name twice
- two rules "pay", the first with approval by two people and the second with none: `read_rules` refuses the file and names "pay"; the command writes nothing
- the second name written as "p\u0061y": the same refusal
- one rule with "needs": 2 and "needs": 1, or with two keys for "person:ana": the same refusal, with that name
- the same names in two rules: accepted
