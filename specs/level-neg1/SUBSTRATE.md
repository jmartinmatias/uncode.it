# Level −1: Substrate (the runtime contract)

What uncode.it expects each language to provide, and does not build itself. Made a real level on
22 Nov 2026: each contract below has a probe test in TypeScript, Python and Go
(`implementations/<lang>/level-neg1/substrate/`). A probe checks the part uncode relies on, and
records the language facts that differ, so that a change in a runtime shows up as a failing test.

Measured on 22 Nov 2026 with Node 22, Python 3.13 and Go 1.22 or later.

## The contracts

| # | Contract | What uncode relies on | Used by |
|---|---|---|---|
| 1 | Function values | functions are values: passed, returned, stored | every level 0 block |
| 2 | Closures | a returned function keeps the variables it was made with | constant, curry, partial, memo |
| 3 | Recursion | a function can call itself; at least 500 levels deep | loop, reduce on nested data, deepEquals |
| 4 | Short-circuit | `and` and `or` skip the second operand when the first decides | and, or, guard |
| 5 | Exceptions | an error thrown deep inside propagates to the caller and can be caught | try-catch, fallback, retry, tap |
| 6 | Concurrency | a task can wait without blocking others | race, timeout, defer, debounce |
| 7 | Ordered lists | a list keeps the order its items were added in | map, filter, reduce, pipe |
| 8 | Key order | iterating a map gives its keys in some order | anything that lists keys |
| 9 | Numbers | integers and floats behave as below | equals, compare, every number block |
| 10 | Text | strings compare in some fixed order | compare on strings |
| 11 | Clock | a monotonic clock that never goes backwards, and wall time in UTC | every record that says when; timeouts |
| 12 | Hashing and signing | SHA-256, and HMAC-SHA-256 to sign with a secret key | hash (level 0), the log and chain above it |
| 14 | Effects | the runtime can run a command that acts on the outside world; it can succeed, fail, hang, or succeed without the caller ever learning it | start, done and fail in gate (level 3); effects in nolo |
| 13 | Public-key signatures | Ed25519 (RFC 8032): sign with a secret key, check with the public one. Built into Node and Go. Not in the standard library of Python or Rust, so written out in the level 1 `signature` brick and checked against the RFC vectors and against Node and Go. lunna can check a signature, not make one | signature (level 1), signed approvals in gate (level 3) |

## Where the three languages differ

| Fact | TypeScript (Node) | Python | Go | What level 0 must do |
|---|---|---|---|---|
| Recursion depth before failure | about 10,000 | about 1,000 (`sys.getrecursionlimit()`) | grows its stack; 200,000 is fine | deep data must stay under 1,000 levels in Python, or the block must loop instead of recursing |
| Largest exact integer | 2^53 − 1 (`Number.MAX_SAFE_INTEGER`); 2^53 + 1 rounds to 2^53 | unbounded | 2^63 − 1; one more silently wraps to −2^63 | never assume integers are exact past 2^53 across languages |
| NaN equals itself (language `==`) | no | no | no | equals and compare handle NaN themselves (done) |
| −0 equals 0 | yes | yes | yes | nothing to do |
| 0.1 + 0.2 equals 0.3 at run time | no | no | no | never compare computed floats with `==` |
| `true == 1` | no (`===`) | **yes** | does not compile | level 0 says no in every language (done, 22 Nov) |
| `1 == 1.0` | yes (one number type) | yes | does not compile (two types) | level 0 says yes where the language allows the question |
| Map key order | insertion order | insertion order | **random on every run** | never rely on key order; sort keys when order matters |
| String order of "｡" (U+FF61) and "😀" (U+1F600) | "😀" first: compares UTF-16 code units | "｡" first: compares code points | "｡" first: compares UTF-8 bytes | level 0 compares by code point in every language (decided and fixed 22 Nov 2026) |
| Length of "😀" | 2 (UTF-16 units) | 1 (code point) | 4 (bytes) | never use length as a character count across languages |
| Monotonic clock | `performance.now()` | `time.monotonic()` | `time.Now()` carries one | use it for durations, never wall time |
| SHA-256 and HMAC in the standard library | yes (`node:crypto`) | yes (`hashlib`, `hmac`) | yes (`crypto/sha256`, `crypto/hmac`) | level 0's hash gives the same result everywhere (24 shared vectors) |

## Decided for level 0

compare on strings uses code point order in every language (owner, 22 Nov 2026): what Python and Go
already did, the same as UTF-8 byte order, and what Unicode calls binary order. TypeScript now
compares with `codePointAt` instead of `<`. The probe above still records JavaScript's own `<`, so
the reason for the extra code stays visible.

## Rust (added 22 Nov 2026, Rust 1.97)

Probe: `implementations/rust/level-neg1/tests/substrate.rs` (14 checks).

| Fact | Rust |
|---|---|
| Recursion depth | bounded by the thread's stack, which does not grow (2 MB for spawned threads); overflow aborts the process and cannot be caught |
| Largest exact integer | 2^63 − 1 for i64 (i128 exists); plain `+` panics on overflow in debug builds and wraps in release builds; `checked_add` and `wrapping_add` make the choice explicit |
| NaN equals itself | no |
| `true == 1`, `1 == 1.0` | do not compile: several level 0 bugs cannot be written |
| Map key order | `HashMap`: random per map; `BTreeMap`: sorted |
| String order | UTF-8 bytes, which is code point order: already what level 0 chose |
| Length of "😀" | 4 bytes with `len()`, 1 with `chars().count()` |
| Clock | `Instant` (monotonic) and `SystemTime` (wall) |
| SHA-256 and HMAC | **not in the standard library**: level 0's hash carries its own SHA-256, checked against the published vectors |

## lunna (added 22 Nov 2026)

Probe: `implementations/lunna/level-neg1/substrate.lunna` (15 checks). lunna is uncode's own language
(specs/lunna/LANGUAGE.md), built so that the differences in the table above cannot occur: NaN equals
itself, whole numbers are exact at any size, record keys are sorted, text compares by code point,
`true` is not 1. Hashing is built in. Contracts 6 (concurrency) and 11 (clock) are not provided: a
lunna program cannot know what time it is, which keeps every run repeatable. Signing with a secret
key is not provided either. nolo, which runs on lunna, inherits all of this.

## What is not tested here

Hardware (level −2): registers, clock, I/O. uncode never touches them. Two hardware facts matter.
Number formats reach it through this level and are tested above. What a disk keeps after a crash is
the storage contract of level −2 (`specs/level-neg2/STORAGE.md`, added 7 Dec 2026), which the keeper
relies on. Until that date this section said number formats were the only hardware facts that matter.
