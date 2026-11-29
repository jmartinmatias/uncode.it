# BUGS.md: every error this project says it found, recounted

This ledger was made on 24 Nov 2026 by an independent reader, not by the author of the fixes. It was asked to recount the "67 errors found and fixed" after an audit found that number overstated. Short version: the 67 are 42 distinct faults; 35 of the 67 places failed the spec as it stood, 28 were behaviour we chose where the spec was silent, 4 were wrong statements in specs. Almost all were found by reading and probing the code while writing its rules, not by a proof failing.

Numbers in square brackets point into the working conversation, which is not in this repository. New findings go at the end, with the same columns.

---

# Ledger of the "errors found and fixed" in uncode.it

Independent recount. Repository read only through `git log` and `git show`. Old code was copied to a scratch folder with `git archive` and run there for some checks; nothing in the checkout was touched. No outside service was contacted.

## 1. What the 67 is

The running totals in the conversation (5, 8, 10, 16, 18, 21, 27, 28, 31, 35, 37, 38, 41, 45, 52, 60, 67) add up exactly. My reconstruction gives the same 67 items: 63 code items and 4 spec items.

Two things differ from how the number is usually described:

- **The 67 stops at defer.** The six "bugs found and fixed" in `result` (commit `cb8985f`, message [493]) were reported but never added to a running total. So the project has claimed 73 items in all. They are rows 68 to 73 below.
- **The 67 is not "levels −3 to 2".** It holds 2 items at level −3, 3 at level 0, 60 at level 1, 1 at level 2 (fetcher) and 1 at level 3 (worker).

Listed under "Found" in commit messages but **not** counted in the 67, so not rows here: TypeScript retry waiting 200/400 (folded into the retry spec item), Go putting NaN first (changed as policy), Go `MergeAny(a, nil)` (folded into the merge row), Python race tie order, the `iterateUntil` reporting form (called a "design gap" in [455]; it is a new feature, class C), the 49 Python tests that never ran, and the 17 TypeScript test files that could not fail.

## 2. How I classed each item

Judged against `SPEC.md` and `SCENARIOS.md` as they stood in the parent of the fixing commit.

- **A**: broke a spec line or scenario as it stood, or is a defect on any fair reading (crash, hang, wrong result on documented input).
- **B**: the spec was silent or unclear and the assistant chose a behaviour (hardening, edge-case policy).
- **C**: a new feature or option.
- **L**: a wrong statement in a spec or law file, not code.

When unsure between A and B, I chose B and say so.

"How found" uses the conversation's own progress notes. *proof* means a Lean statement failed, or a test written straight from a proved rule failed. *reading/probe* means the code was read or a small script was run. Where the Lean rule was written before the code was checked, I say so, but it is still a probe: Lean never reads the code.

"Checked" in the last column means I ran the old code myself and saw the fault.

## 3. Root cause ids

| Id | Root cause | Rows |
|---|---|---|
| RC01 | compare had no rule for NaN | 1 |
| RC02 | Python equals and deep_equals used different rules for single values | 2 |
| RC03 | Law "pipe is compose reversed" was false | 3 |
| RC04 | Law "every function has a fixed point" was false | 4 |
| RC05 | TypeScript ordered text by UTF-16 unit | 5 |
| RC06 | Python timeout: thread pool waited for the work on the way out | 6 |
| RC07 | Python: the work's own TimeoutError was taken for the time limit | 7, 9, 10 |
| RC08 | TypeScript timeout: a throwing clean-up left the promise unsettled | 8 |
| RC09 | Retry spec contradicted itself on exponential waits | 11 |
| RC10 | Retry: a bad attempt limit ran the work zero times | 12, 13 |
| RC11 | Python: a plain function returning an awaitable was used un-run | 14, 17, 18, 20, 24, 28, 30, 38, 41, 43, 64, 180, 191 |
| RC12 | Python retry: negative delay made sleep raise | 15 |
| RC13 | Go retry: no options meant delay 0, not 1000 ms | 16 |
| RC14 | Python race cancelled the losers | 19 |
| RC15 | TypeScript settled race replaced the real errors | 21 |
| RC16 | Python passed the index to functions that did not ask for it | 22, 23, 42 |
| RC17 | TypeScript reduce ignored an explicit undefined start value | 25 |
| RC18 | Go filter called the test twice per element | 26 |
| RC19 | Filter spec example of "truthy" fitted TypeScript only | 27 |
| RC20 | TypeScript async form: a plain function that throws escaped past `.catch()` | 29, 45 |
| RC21 | Go split lacked the at-once form and the can-fail form | 31 |
| RC22 | merge result shared nested data with the inputs | 32, 33, 34 |
| RC23 | Python merge accepted plain values | 35 |
| RC24 | join accepted a string or dict as the list | 36 |
| RC25 | TypeScript join passed missing values as undefined | 37 |
| RC26 | guard: a check that threw brought guard down | 39, 40 |
| RC27 | TypeScript iterateUntil: bad limit | 44 |
| RC28 | debounce leading mode dropped the last call of a burst | 46 |
| RC29 | Python debounce: leading call stayed "waiting", so flush fired it again | 47 |
| RC30 | Python debounce: fn called while holding the lock | 48 |
| RC31 | A timer already firing could not be cancelled and acted on newer state | 49, 60 |
| RC32 | JavaScript timers overflow above 2^31 ms (24.8 days) | 50, 57, 66, 102, 178 |
| RC33 | Go: arguments read at firing time | 51, 59 |
| RC34 | Python debounce: infinite delay crashed the timer thread | 52 |
| RC35 | TypeScript throttle: a trailing firing did not start a new interval | 53 |
| RC36 | TypeScript throttle: cancel reopened the gate | 54 |
| RC37 | TypeScript throttle: zero interval still used a timer | 55 |
| RC38 | throttle had no `leading` option in TypeScript and Python | 56 |
| RC39 | Python throttle: "last fired" started at clock zero | 58 |
| RC40 | Python defer returned a bare coroutine, not a scheduled task | 61, 62, 63 |
| RC41 | TypeScript defer: cancel rejected a promise nobody handled | 65 |
| RC42 | Go defer: very long delay overflowed the duration | 67 |
| RC43 | result equals: NaN not equal to itself | 68 |
| RC44 | result unwrap: error turned into text | 69 |
| RC45 | Go result Equals panicked on values `==` cannot compare | 70 |
| RC46 | Go result TryCatch did not catch a panic | 71 |
| RC47 | Python result: a non-result was read as a failure | 72 |
| RC48 | result equals took no function for errors | 73 |

42 root causes cover the 67. 48 cover all 73.

## 4. The ledger

Rows 1 to 67 are the counted items, in the order found. Rows 68 to 73 were claimed but never added to the total.

| # | Brick | Lvl | Lang | What was wrong | Fix | Class | Basis: the spec before the fix | RC | How found |
|---|---|---|---|---|---|---|---|---|---|
| 1 | compare | 0 | Python (Go changed too) | With NaN, Python answered 1 both ways round, so a list holding NaN did not sort. | `0fd2135` | B | Spec had no NaN rule. Its consistency line reads "if compare(a,b) = -1 then compare(b,a) = 1", which 1/1 does not break as written. The owner chose "NaN last". Unsure A/B; chose B. | RC01 | probe. [53] probed NaN before the Lean file existed ([54]). |
| 2 | equals | 0 | Python | `equals(1, 1.0)` true but `deep_equals` false; `equals(True, 1)` true but `deep_equals` false. | `4ed7e3c` | B | Spec silent on int/float/bool and on the two agreeing. An existing test pinned `equals(True, 1) is True`; it was changed. | RC02 | proof. [72]: a test written from the proved rule failed in Python. |
| 3 | category-theory laws | −3 | spec | Law said pipe(f, g) is compose(g, f). Level 0 compose already runs left to right. | `9af477f` | L | Old law: "pipe(f, g)(x) ≡ compose(g, f)(x)". Level 0 spec: "compose(f, g) → g(f(x))". | RC03 | proof. [79]: Lean showed it false. |
| 4 | lambda-calculus laws | −3 | spec | Law said a fixed point exists; `not` has none. | `9af477f` | L | Old law: "there exists a fixed point where f(x) = x". Loosely worded, but false as written. | RC04 | proof. [79]. |
| 5 | compare | 0 | TypeScript | Text ordered by UTF-16 unit, so an emoji sorted before U+E000..U+FFFF; Python and Go gave the opposite. | `1c2a9bf` | B | Spec: "lexicographic for strings". Says nothing on which unit. The owner chose code points [739]. | RC05 | probe. Level −1 probe test [90], [119]. |
| 6 | timeout | 1 | Python | Sync form returned its TimeoutError only when the work had finished: 0.1 s limit on 1 s of work took 1 s. | `eaf7d91` | A | "If the operation doesn't complete within the limit, it fails." The limit did not bound the wait. | RC06 | reading/probe. Fix tests existed [365] before the Lean file built [366]. Report credits the proofs. |
| 7 | timeout | 1 | Python | The work's own TimeoutError was renamed to the brick's and the clean-up ran. | `eaf7d91` | A | "Must not suppress the operation's own errors"; S9 "rejects with 'custom error' (not TimeoutError)". | RC07 | reading/probe, as row 6. |
| 8 | timeout | 1 | TypeScript | A clean-up that threw left the caller with no outcome, and an uncaught exception. | `eaf7d91` | A | Spec silent on a throwing clean-up, but a call that never settles is a hang. | RC08 | reading/probe, as row 6. |
| 9 | worker | 3 | Python | A task failing at once with its own TimeoutError was reported as hitting the limit. | `da6b8e4` | A | Spec: "Timeout: per-task timeout, exceeded tasks are cancelled". The task had not exceeded it. Same fault as row 7. | RC07 | reading. Pattern search [371]. |
| 10 | fetcher | 2 | Python | Same as row 9, in fetcher. | `da6b8e4` | A | Spec: "Error type preservation: network vs validation vs timeout". Same fault as row 7. | RC07 | reading. Pattern search [371]. |
| 11 | retry | 1 | spec | Formula said delay × 2^attempt; scenario S4 expected 100, 200, 400. | `c41abab` | L | The two lines were both in the spec. TypeScript followed the formula, Python and Go the example. | RC09 | reading/probe. [385], before the proofs. |
| 12 | retry | 1 | TypeScript | maxAttempts NaN ran the work zero times and threw `undefined`. | `c41abab` | B | Spec: "maxAttempts: integer (default 3)". Silent on a value that is not a number. | RC10 | reading/probe. [385]. |
| 13 | retry | 1 | Python | max_attempts 0 or less ran the work zero times and raised TypeError. | `c41abab` | B | Same line. Silent on zero or less. | RC10 | reading/probe. [385]. |
| 14 | retry | 1 | Python | `retry_async(lambda: fetch())` handed the coroutine back un-run, as a success. | `c41abab` | A | S11: "retry(() => fetch("url").then(...))", a plain function returning a promise. "Must handle both thrown exceptions and async rejections". | RC11 | reading/probe. [385]. |
| 15 | retry | 1 | Python | A negative delay made `sleep` raise, hiding the real error. | `c41abab` | B | Spec: "delayMs: integer". Silent on negatives. | RC12 | reading/probe. [385]. |
| 16 | retry | 1 | Go | A bare `Retry(op)` used delay 0. | `c41abab` | A | "delayMs: integer (default 1000)"; S9 "exponential backoff from 1000ms". Old code only defaulted when the delay was below 0. | RC13 | reading/probe. Fixed before the proofs [386]. |
| 17 | fallback | 1 | Python | Async form took an un-run coroutine as success, so the next function never ran. | `4114a88` | A | "Async variant: fallbackAsync — handles promise-returning functions". | RC11 | reading. [404]: same fault as retry, before the proofs. |
| 18 | try-catch | 1 | Python | Same, so the handler never ran. | `4114a88` | A | "Async variant: tryCatchAsync — handles promise-returning functions". | RC11 | reading. [404]. |
| 19 | race | 1 | Python | The losers were cancelled. | `640df0b` | A | "Remaining functions continue to execute (they are not cancelled)"; S6. | RC14 | unknown. |
| 20 | race | 1 | Python | An un-run coroutine won the race at once. | `640df0b` | A | S1 uses plain functions that return promises. | RC11 | reading. Named as pending in [407]. |
| 21 | race | 1 | TypeScript | Settled race, all failed: threw a new "All functions rejected" and lost the real errors. | `640df0b` | A | S8: "rejects (last error)". | RC15 | unknown. |
| 22 | reduce | 1 | Python | The index was always passed, so a two-argument reducer raised TypeError; `reduce(min)([3, 9, 4])` gave 1. | `7bcb64d` | A | S1: "reduce((acc, x) => acc + x, 0)([1, 2, 3, 4]) → 10" failed as written. Checked. | RC16 | reading/probe. [415], before the proofs. |
| 23 | map, filter | 1 | Python | An optional second parameter received the index: `map(round)([1.26, 2.57])` gave `[1.0, 2.6]`. | `7bcb64d` | B | "fn receives (element, index) — index is optional second argument". An existing test relied on the old behaviour; the assistant changed it and said so [418]. Checked. | RC16 | reading/probe. [415]. |
| 24 | map, filter, reduce, pipe | 1 | Python | Async forms used an un-run coroutine as the answer; async filter kept every element. | `7bcb64d` | A | pipe: "handles promise/future-returning functions"; filter: "awaits predicate for each element". Checked for filter. | RC11 | reading/probe. [415]. |
| 25 | reduce | 1 | TypeScript | An explicit `undefined` start value was ignored. | `7bcb64d` | B | "acc = initialValue (if provided)". Silent on `undefined` passed on purpose. Unsure A/B; chose B. | RC17 | reading/probe. [415]. |
| 26 | filter | 1 | Go | The test ran twice per element, so a test that remembers what it saw kept nothing. | `7bcb64d` | A | "Applies predicate to each element". Old code had two passes, each calling the test. Checked by reading. | RC18 | reading/probe. [415]. |
| 27 | filter | 1 | spec | The "truthy" example (S6: `{}` passes) fits TypeScript only. | `7bcb64d` | L | "Truthy, not strict true — 1, "yes", {}, [] all pass". Not false, only tied to one language. Weakest of the four L items. | RC19 | reading. [414]: read the specs first. |
| 28 | select | 1 | Python | Async form took an un-run coroutine as true, so the first case always matched. | `eccad41` | A | "Async variant: selectAsync". No scenario covers it; wrong result on the documented form. | RC11 | reading. Named in [407]; [420]. |
| 29 | split | 1 | TypeScript | In splitAsync a plain function that threw made the call throw, past `.catch()`. | `3a96e3d` | B | "If any function throws, split throws (fail-fast)". Silent on throw versus rejected promise. Unsure A/B; chose B. | RC20 | unknown. [425] names only Python and Go. |
| 30 | split | 1 | Python | Async form left an un-run coroutine in the results. | `3a96e3d` | A | S8, S9 use plain functions that return promises. Checked. | RC11 | reading. [425]. |
| 31 | split | 1 | Go | No at-once form and no form for functions that can fail. | `3a96e3d` | A | "Async variant: splitAsync — runs all concurrently"; S8 could not pass. An omission, not misbehaviour; `SplitErr` is a new function. Unsure A/C; kept A because the spec asked for it. | RC21 | reading. [425]. |
| 32 | merge | 1 | TypeScript | The result shared nested records and lists with both inputs. | `6be6f4e` | B | "Does NOT mutate any input — always returns new". merge itself did not change the inputs and S8 passed. Deep copy is a stricter reading. Unsure A/B; chose B. | RC22 | probe. [429], [430]. |
| 33 | merge | 1 | Python | Same, with the first input, and list items with both. | `6be6f4e` | B | As row 32. Checked: changing the result changed the first input. | RC22 | probe. [430]. |
| 34 | merge | 1 | Go | Same, nested maps; `MergeAny(a, nil)` gave back `a` itself. | `6be6f4e` | B | As row 32. | RC22 | probe. [430]. |
| 35 | merge | 1 | Python | `merge(1, 2)` gave 2 without complaint. | `6be6f4e` | B | "Mismatched types: throws TypeError (can't merge object with array)". Silent on plain values. [434]: "The old behaviour was written down as intended in the code". Checked. | RC23 | probe. [429]. |
| 36 | join | 1 | TypeScript, Python | A string was taken as a list of its letters; in Python a dict as its keys. | `92aa6e4` | B | "Receives an array of values". Silent on other inputs. Checked in Python. | RC24 | probe. [438]. |
| 37 | join | 1 | TypeScript | Too few values reached the joiner as `undefined`, so `a + b` gave NaN. | `92aa6e4` | B | Spec silent. This is how JavaScript calls work. | RC25 | probe. [438]. |
| 38 | if-then | 1 | Python | Async form took an un-run coroutine as true, so "then" was always taken. | `7a99bc6` | A | "ifThenAsync — handles async predicates and branches". Checked. | RC11 | reading. Named in [407]. |
| 39 | guard | 1 | TypeScript | A check that threw brought the whole guard down. | `2597844` | A | "Must be pure: no side effects, no mutation, no exceptions thrown"; S8 null input. | RC26 | unknown. |
| 40 | guard | 1 | Go | Same, with a panic. | `2597844` | A | As row 39. | RC26 | unknown. |
| 41 | guard | 1 | Python | Async form: an un-run check counted as passed. | `2597844` | A | "Async variant: guardAsync for async checks". Checked: a failing check returned ok. | RC11 | unknown. Same pattern as before, but the notes do not say. |
| 42 | loop | 1 | Python | map_over, filter_by, reduce_into always passed the index. | `8f1fc84` | A | S1, S4, S6 as written raised TypeError. Checked. | RC16 | unknown. |
| 43 | loop | 1 | Python | The three async forms took an un-run coroutine as the answer. | `8f1fc84` | A | "Async variants: mapOverAsync, filterByAsync, reduceIntoAsync". Checked. | RC11 | unknown. |
| 44 | loop | 1 | TypeScript | iterateUntil with a limit that is not a number took no step; zero or less took one. | `8f1fc84` | B | "maxIter: integer (safety limit, default 10000)". The new rule ("zero or less takes no step") was written in the same commit. | RC27 | unknown. |
| 45 | loop | 1 | TypeScript | mapOverAsync threw past `.catch()` when a plain function threw at once. | `8f1fc84` | B | Spec silent. Same fault as row 29. | RC20 | unknown. |
| 46 | debounce | 1 | TypeScript, Python | Leading mode never fired the last call of a burst. | `1629eef` | A | S7: "calls → [1, 3]". The behaviour line ("fires on first call, then waits") was unclear and two existing tests said `[1]`; the scenario is explicit. | RC28 | probe. [459]: "reproduced". Lean model was being written at the same time [458]. |
| 47 | debounce | 1 | Python | After a leading call, flush fired the same call again, even long after. | `1629eef` | A | "flush — executes immediately if pending"; S6 "Flush with nothing pending — no-op". A call already run was run twice. Checked by reading. | RC29 | probe. [459]. |
| 48 | debounce | 1 | Python | Leading mode called fn while holding the lock; fn calling cancel hung. | `1629eef` | A | Spec silent, but a hang. The old code even says "Release lock before calling fn" and does not. Checked by reading. | RC30 | probe. [459]. |
| 49 | debounce | 1 | Python, Go | A timer that had started to fire could fire a newer call early. | `1629eef` | A | S8: "No execution before delay". A narrow thread race; plausible from the old Python code, not reproduced by me. | RC31 | probe. [459]. |
| 50 | debounce | 1 | TypeScript | A delay above 24.8 days, or infinite, fired after 1 ms. | `1629eef` | B | "delayMs: number". Silent on limits. | RC32 | probe. [459]. |
| 51 | debounce | 1 | Go | Arguments were read at firing time, so a changed slice changed the call. | `1629eef` | B | "calls fn with the arguments from the LAST call". Silent on the caller changing them later. | RC33 | probe. [459]. |
| 52 | debounce | 1 | Python | An infinite delay crashed the timer thread. | `1629eef` | B | Silent on infinity. The call never ran before or after; only the traceback is gone. | RC34 | probe. [459]. |
| 53 | throttle | 1 | TypeScript | After a trailing firing the next call fired at once, 1 ms later. | `59cd0f1` | A | "intervalMs: number (minimum time between executions)". | RC35 | probe, Lean rule written first. [467], [468]. |
| 54 | throttle | 1 | TypeScript | cancel reopened the gate. | `59cd0f1` | B | ".cancel() — cancels any pending trailing execution". Silent on the gate. An existing test was named "after .cancel(), next call fires immediately"; it was changed. | RC36 | probe, Lean rule written first. [468]. |
| 55 | throttle | 1 | TypeScript | With a zero interval only one call in three fired. | `59cd0f1` | A | S9: "Zero interval — every call fires ... count → 3". | RC37 | probe, Lean rule written first. [468]. |
| 56 | throttle | 1 | TypeScript, Python | No `leading` option. | `59cd0f1` | A | S10 uses "{ leading: false, trailing: true }" and could not be written. An omission; could be read as C. | RC38 | probe, Lean rule written first. [468]. |
| 57 | throttle | 1 | TypeScript | An interval above 24.8 days let a call through every millisecond. | `59cd0f1` | B | Silent on limits. | RC32 | probe, Lean rule written first. [468]. |
| 58 | throttle | 1 | Python | The first call was swallowed when the interval was longer than the machine's uptime; always for infinite or NaN. | `59cd0f1` | A | S1: "First call fires immediately". Old code started "last fired" at 0 on a clock that counts from boot. Checked by reading. The infinite and NaN part alone would be B. | RC39 | probe, Lean rule written first. [468]. |
| 59 | throttle | 1 | Go | Arguments of the waiting call were read at firing time. | `59cd0f1` | B | As row 51. | RC33 | unknown. [468] confirms only TypeScript and Python items. |
| 60 | throttle | 1 | Python, Go | A cancelled timer that had started to fire "is now ignored". | `59cd0f1` | B | No wrong outcome is shown. In the old Python code a cancel already emptied the waiting call. Hardening. | RC31 | unknown. Not among the six confirmed in [468]. |
| 61 | defer | 1 | Python | Nothing was scheduled; the work ran only if awaited, and the delay started then. | `9cb48db` | A | S2: "defer(() => order.push("deferred")); ... await sleep(10); order → ["sync", "deferred"]". | RC40 | reading/probe. [477], [478], before the Lean model. |
| 62 | defer | 1 | Python | Awaiting the promise twice raised RuntimeError. | `9cb48db` | A | "Returns a promise". A crash; same cause as row 61 (a bare coroutine). | RC40 | reading/probe. [478]. |
| 63 | defer | 1 | Python | After cancel, the await still waited the whole delay. | `9cb48db` | B | S4: "cancel(); await promise → rejects with CancelledError". It did reject, late. Silent on when. Same cause as row 61. | RC40 | reading/probe. [478]. |
| 64 | defer | 1 | Python | An async function was handed back un-run. | `9cb48db` | B | "fn: () → A". The spec names no async form for defer. Unsure A/B; chose B. | RC11 | reading/probe. [478]. |
| 65 | defer | 1 | TypeScript | cancel with nobody awaiting ended the program (unhandled rejection). | `9cb48db` | A | S3 as written does exactly this. | RC41 | reading/probe. [478]. |
| 66 | defer | 1 | TypeScript | A delay above 24.8 days ran after 1 ms. | `9cb48db` | B | Silent on limits. | RC32 | reading/probe. [478]. |
| 67 | defer | 1 | Go | A delay above about 292 years wrapped negative and ran at once. | `9cb48db` | B | Silent on limits. | RC42 | unknown. [478] lists "two in TypeScript, five in Python", no Go item. |
| 68* | result | 2 | TypeScript, Python, Go | equals said a result holding NaN was not equal to itself. | `cb8985f` | B | "equals(res1, res2, eqFn?)". Silent on NaN. Follows the level 0 rule, not this spec. | RC43 | reading. [486], then confirmed after the Lean laws [487]. |
| 69* | result | 2 | TypeScript, Python, Go | unwrap turned the error into text; an object became "[object Object]". | `cb8985f` | B | "unwrap(Err("failed")) → ERROR: "failed"". The old message did carry the text. An improvement. | RC44 | reading. [486]. |
| 70* | result | 2 | Go | Equals panicked on values `==` cannot compare (a slice inside an `any`). | `cb8985f` | A | A crash on a plain call. | RC45 | reading. [486]. |
| 71* | result | 2 | Go | TryCatch let a panic through. | `cb8985f` | A | "tryCatch(fn) — Wrap imperative function that throws, return result". Go's function already returns an error, so B is arguable. | RC46 | reading. [486]. |
| 72* | result | 2 | Python | A value that was no result was quietly treated as a failure. | `cb8985f` | B | Spec silent on wrong input. | RC47 | reading. [486]. |
| 73* | result | 2 | TypeScript, Python | equals could not take a function to compare errors. | `cb8985f` | C | The spec gives one function: "equals(res1, res2, eqFn?)". A new option. | RC48 | reading. [486]. |

\* Not in the 67.

## 5. Summary

### The counted 67

| | Count |
|---|---|
| Class A (real against the spec, or a defect on any reading) | 35 |
| Class B (spec silent, behaviour chosen) | 28 |
| Class C (new feature) | 0 |
| Class L (wrong spec statement) | 4 |
| Distinct root causes | 42 |
| Distinct root causes among class A | 21 |
| Found by a proof or a law | 3 (rows 2, 3, 4) |
| Found by reading the code or a probe script | 51 |
| How found not shown | 13 |

Per level: −3: 2. Level 0: 3. Level 1: 60 (58 code, 2 spec). Level 2: 1 (fetcher). Level 3: 1 (worker).

Class by level: level −3 is 2 L. Level 0 is 3 B. Level 1 is 33 A, 25 B, 2 L. Levels 2 and 3 are 1 A each.

### All 73 claimed (67 plus the six result items)

A 37, B 31, C 1, L 4. Root causes 48, of which 23 have a class A item. Proof 3, reading or probe 57, unknown 13. Level 2 becomes 7.

### What this means

- 63 "bugs in code" is 35 real faults by my reading, and those are 21 different faults. The largest repeat is one Python fault counted 11 times (10 of them class A).
- 28 of the 63 are choices where the spec said nothing: NaN, very long or infinite delays, zero or negative limits, wrong input types, shared inner data.
- Of the 4 "wrong laws", 2 are false mathematical laws, 1 is a real contradiction inside a spec, and 1 is an example that fitted one language only.
- No row was found by Lean rejecting something about the code. Lean never reads the code. Three rows came from a proof or a proved rule: the two level −3 laws, and the Python equals rule. In 6 throttle rows the Lean rule was written before the code was checked; in most other rounds the progress notes put the fixes before the proofs.
- The repeats are not worthless. Each repeat was a separate place that needed a fix, and I confirmed many by running the old code. The fair headline is "about 21 distinct real faults, fixed in 35 places, plus 28 hardening choices and 4 spec corrections".

## 6. Items I am least sure about

1. **Rows 32 to 34, merge sharing inner data (B).** Many reviewers would call this a real bug. I chose B because the spec line ("does not mutate any input, always returns new") was met as written. If these count as A: 38 A, 25 B, and 22 class A root causes.
2. **Row 1, NaN in compare (B).** Python's answer was not an order at all, which leans A. The spec was silent, and the task names NaN as a policy matter.
3. **Rows 31 and 56, missing forms the spec asked for (A).** They are omissions, fixed by adding functions or options. They could be read as C.
4. **Rows 29 and 45, TypeScript throw past `.catch()` (B).** A common source of real trouble, but the spec did not say.
5. **Row 25, TypeScript reduce with explicit undefined (B).** The native `reduce` does tell the two cases apart, which leans A.
6. **Rows 49 and 60, the stale timer.** Row 49 is A from reading the old Python code; I did not reproduce the race, and I did not read the Go side. Row 60 is B because no wrong outcome is shown.
7. **Row 64, defer with an async function (B)**, though the same fault is A in ten other rows where the spec names an async form.
8. **Row 71, Go TryCatch and panics (A).** B is arguable.
9. **Rows 12 and 13 share one root cause (RC10)** and rows 61 to 63 share one (RC40). Splitting them would add 3 to the root cause count.
10. **"How found" for timeout (rows 6 to 8).** Inferred from the order of two progress notes, not stated. 13 rows have no evidence either way.
11. **Row 27 as an L item.** It is a clarification more than a wrong law.

I did not run the old TypeScript or Go code. Rows marked "Checked" were run in Python or read line by line in the old source.

```json
{"claimed_total": 67, "items": 67, "class_A": 35, "class_B": 28, "class_C": 0, "class_L": 4, "distinct_root_causes": 42, "distinct_root_causes_class_A": 21, "found_by_proof": 3, "found_by_reading_or_probe": 51, "found_unknown": 13}
```

The JSON covers the counted 67. With the six uncounted result items: items 73, A 37, B 31, C 1, L 4, root causes 48 (23 in class A), proof 3, reading or probe 57, unknown 13.

## 7. Later findings (added by the author, same columns, not independently recounted)

From here on each brick's findings are written down in three classes at the time they are found, instead of one "bugs" number.

| # | Brick | Level | Language | What was wrong | Fix | Class | Against the spec as it stood | Root cause | How found |
|---|---|---|---|---|---|---|---|---|---|
| 74 | option | 2 | spec | Scenario S9 said `some(null).isNone() → true`; SPEC.md said `some(null) → Some(null)`. The two contradict, and S9 breaks the spec's own law 2 (left identity). No code followed S9. | option commit, 24 Nov 2026 | L | Both lines quoted are from the files as they stood. | RC49 | reading the spec beside its scenarios; then stated and proved in Lean as `option_collapsing_null_breaks_left_identity`. |
| 75 | option | 2 | Go | `Equals` panicked on values `==` cannot compare (a slice inside an `any`). | same | A | A crash on a plain call. | RC45 (same as row 70) | reading, then a repro test. |
| 76 | option | 2 | TypeScript, Python, Go | `equals` said an option holding NaN was not equal to itself. | same | B | "equals(opt1, opt2, eqFn?)". Silent on NaN. Follows the level 0 rule. | RC43 (same as row 68) | reading, then a repro. |
| 77 | option | 2 | Python | A value that was no option was quietly treated as nothing. | same | B | Spec silent on wrong input. | RC47 (same as row 72) | reading, then a repro. |
| 78 | validator | 2 | spec | SPEC.md says `validate` short-circuits on the first error; SCENARIOS.md S3 and S4 say all errors are collected and it does not short-circuit. TypeScript built only collect-all, Python only stop-at-first, Go both. | validator commit, 24 Nov 2026 | L | Both quoted from the files as they stood. The spec's holdout list names both modes, so the spec now says the brick has both and lists what each language lacks. No code was unified. | RC50 | reading the three implementations side by side. |
| 79 | validator | 2 | Go | `Or` replaced the messages of both failing sides with the fixed text "neither validator passed". | same | A | Law in SPEC.md: "Error chaining: errors preserve through validation chains". The line is short; B is arguable. | RC51 | reading the code. The Lean rule `validator_or_keeps_every_message` was written before the fix and the old code plainly did not meet it; I did not run a test against the old code. |
| 80 | validator | 2 | TypeScript | The plain validator given an async check passed every value: a promise is truthy. | same | B | The spec has a separate async form; the types forbid this call; the spec is silent on misuse. Now a TypeError. | RC52 | reading, then a repro. |
| 81 | validator | 2 | Python | The plain validator given an async predicate passed every value: an un-run coroutine is truthy. | same | B | As row 80. Same family as RC11, but here the caller used the wrong form. | RC11 | reading, then a repro. |
| 82 | circuit-breaker | 2 | Python | A success did not wipe the count: fail, success, fail opened a breaker whose limit was two. | breaker commit, 24 Nov 2026 | A | SCENARIOS S8 "Success resets failure counter"; SPEC holdout 5 "Reset on success". S8's own example happened to pass. | RC53 | reading the three versions side by side, then a repro. |
| 83 | circuit-breaker | 2 | Python | A plain function handing back async work counted as a success at once; its failures were never seen. | same | A | The scenarios all use async functions. | RC11 | reading, then a repro. |
| 84 | circuit-breaker | 2 | Go | Reset of a breaker that was already closed kept the failures counted so far. | same | A | SCENARIOS S9 "Manual reset". TypeScript and Python did reset the count. | RC54 | reading, then a repro. |
| 85 | circuit-breaker | 2 | TypeScript, Python, Go | In half-open every call that arrived ran, not one trial. | same | A | SPEC holdout 3 "Half-open: test single request". Only visible with calls in flight at once, so B is arguable. | RC55 | reading, then a repro in TypeScript. |
| 86 | circuit-breaker | 2 | TypeScript, Python, Go | A slow call from the closed period that finished during half-open closed the breaker with no trial made. | same | B | Spec silent on calls in flight across a change of state. | RC56 | reasoning about the model's "one call at a time" limit, then a repro in TypeScript. |
| 87 | circuit-breaker | 2 | TypeScript | A limit that was not a number made a breaker that never opened; a wait that was not a number never ended. | same | B | Spec silent on bad options. | RC57 | reading, then a repro. |
| 88 | circuit-breaker | 2 | Go | A panic in the work was not counted as a failure. | same | B | Spec silent. Needed once trials are one at a time: a panicking trial would otherwise block all later ones. | RC58 | reading while writing the fix for row 85. |
| 89 | fetcher | 2 | spec | SPEC.md's law says the timeout "applies to entire retry chain"; SCENARIOS.md S10 says "Timeout resets per attempt". TypeScript built the first, Python the second, Go both. | fetcher commit, 24 Nov 2026 | L | Both quoted from the files as they stood. Lean proves the two give different answers on the same run. Every language now has both, by addition. | RC59 | reading the three versions side by side; then stated and proved in Lean. |
| 90 | fetcher | 2 | Python | The limit never fired: the request blocked the event loop. A limit of 0.1 s on 0.5 s of work gave a success after 0.5 s. `fetch_all` ran one fetch at a time for the same reason. | same | A | SPEC option "timeout: 5000"; holdout 3 "Timeout". | RC60 | reading, then a repro. |
| 91 | fetcher | 2 | TypeScript | An error the request layer raised itself was reported as "Request timed out" if it was a TimeoutError. | same | A | SPEC law "Error type preservation: network vs validation vs timeout". Same fault as the earlier timeout and retry rows (the work's own TimeoutError taken for the limit). | RC07 (the same fault, now in TypeScript) | reading, then a repro. |
| 92 | fetcher | 2 | TypeScript | After the caller was told "timed out", the retry chain went on sending requests. | same | B | Spec silent on what happens to the chain after the limit. | RC61 | reading, then a repro: 2 requests sent at the answer, 6 in the end. |
| 93 | fetcher | 2 | Go | An answer in the 400s skipped the fallback. | same | B | SCENARIOS S5 "Fallback used after retries exhausted" does not say what a non-retried failure does. | RC62 | reading, with the Lean rule "the fallback decides after failure" in hand. |
| 94 | pool | 2 | spec | SPEC.md describes a pool of resources (acquire, release); SCENARIOS.md describes a limiter for running tasks (`pool(2).map`, `run`, `drain`, `clear`). All three built the first; the second exists in no language. | pool commit, 24 Nov 2026 | L | Both read from the files as they stood. Written into the spec; the limiter was not built. | RC63 | reading. |
| 95 | pool | 2 | TypeScript | More resources than the size when several asked at once: size 2, five askers, five resources made. | same | A | SPEC option "size: n — pool size". | RC64 | reading, then a repro. |
| 96 | pool | 2 | Go | A resource given back twice went into the pool twice: two holders got the same one and another was lost. | same | B | Spec silent on a double release. | RC65 | reading with the Lean rule "an extra release changes nothing" in hand, then a repro. |
| 97 | pool | 2 | Python | The async acquire waited 0.1 s for an idle resource before making one, every time; its limit ran 0.1 s long. | same | B | Spec gives no timing. Measured: 101 ms for the first acquire on an empty pool. | RC66 | reading, then a measurement. |
| 98 | pool | 2 | Python | A resource given back after close was dropped without `on_destroy`. | same | B | SPEC holdout 5 "Cleanup on error" is the nearest line; it does not cover this. | RC67 | reading, then a repro. |
| 99 | scheduler | 2 | spec | SPEC.md describes `schedule`, `scheduleRepeating` and `delay`; SCENARIOS.md describes a task queue with priorities, a concurrency limit, a rate limit, pause and drain. All three built the first; the second exists in no language. | scheduler commit, 24 Nov 2026 | L | Both read from the files as they stood. The third brick in a row whose scenarios describe something else. | RC68 | reading. |
| 100 | scheduler | 2 | TypeScript | A repeating task started with `immediate` that failed asynchronously ended the program as an unhandled rejection. | same | A | SPEC holdout 5 "Error handling"; the code's own comment said repeating tasks do not throw to the caller. | RC69 | reading, then a repro. |
| 101 | scheduler | 2 | TypeScript | A cancel that arrived while the task was running told the waiter "cancelled" although the task ran to the end. | same | B | Spec silent. Follows the defer rule "cancelled is reported only when the work did not run". | RC70 | the Lean rule taken over from defer, then a repro. |
| 102 | scheduler | 2 | TypeScript | A delay or interval above about 24.8 days fired at once: a 30-day repeating task ran 133 times in 0.15 s. | same | B | Spec silent on long waits. The same timer limit as in debounce, throttle and defer. | RC32 | reading, then a repro. |
| 103 | scheduler | 2 | Python | `schedule` gave no way to read the task's result; a failure was only logged. | same | A | SPEC: "`schedule(task, delayMs) → promise<result>`". | RC71 | reading. |
| 104 | scheduler | 2 | Python | A plain function that handed back async work had it thrown away, never run. | same | A | SPEC shows tasks as functions; the code handles async ones only if declared so. | RC11 | reading, then a repro. |
| 105 | scheduler | 2 | Python | A repeating task was timed from the end of the last run: 30 ms of work on a 40 ms interval ran every 71 ms, 7 times in half a second where 12 were due. | same | A | SPEC: "runs every 1s"; holdout 4 "Accurate timing". B is arguable. | RC72 | reading, then a measurement. |
| 106 | scheduler | 2 | Go | A task that panicked ended the whole program and `Await` never returned. | same | A | SPEC holdout 5 "Error handling". Seen by reading the code; not reproduced, since it would end the test run. A test of the fixed behaviour passes. | RC73 | reading. |
| 107 | scheduler | 2 | Go | An interval of zero or less panicked. | same | B | Spec silent on bad intervals. | RC74 | reading, then a repro. |
| 108 | batch | 2 | spec | SPEC.md gives `batch(items, size)` and `batchBy(items, size, fn)`; SCENARIOS.md gives `batch(fn, size, options)` with a concurrency limit, a progress callback and one flat result. All three built the first; the second exists in no language. | batch commit, 24 Nov 2026 | L | Both read from the files as they stood. | RC75 | reading. |
| 109 | batch | 2 | TypeScript | A size that is not a whole number gave wrong chunks: NaN gave one empty chunk and lost every item, 2.5 gave a chunk of three, 0.5 gave empty chunks. | same | B | Spec silent on bad sizes. Breaks the proved rule "nothing is lost". | RC76 | the Lean rule, then a repro. |
| 110 | batch | 2 | TypeScript | A batch processor whose work failed on an automatic flush ended the program as an unhandled rejection; the items were gone. | same | B | The batch processor is not in the spec at all. Same cause as row 100. | RC69 | reading, then a repro. |
| 111 | batch | 2 | Go | Appending to one chunk overwrote the caller's list and the next chunk; the same for `Take`. | same | B | Spec silent on shared memory. TypeScript and Python already copied. | RC77 | reading, then a repro. |
| 112 | batch | 2 | Python | `batch_by` refused a plain function with a TypeError. | same | B | "`batchBy(items, batchSize, processFn)`": silent on whether the work is async. TypeScript takes both. | RC78 | reading, then a repro. |
| 113 | stream | 2 | spec | SPEC.md describes a lazy sequence you pull from (`stream(initial, next)`, `take`, `map`, `filter`, `repeat`); SCENARIOS.md describes a source that pushes to subscribers, with unsubscribe, intervals and a merge in time. All three built the first; the second exists in no language. | stream commit, 24 Nov 2026 | L | Both read from the files as they stood. | RC79 | reading. |
| 114 | stream | 2 | Go | Reading a stream used it up: taking three twice gave 1, 2, 3 then 4, 5, 6; a map used up the stream it was built on; `Zip` lost an element of the longer stream. | same | B | Spec silent on reading twice. Its examples treat a stream as a value; TypeScript and Python already did. | RC80 | the Lean model (a stream is a value), then a repro. |
| 115 | stream | 2 | Go | The zero value crashed, although its comment called it an empty stream. | same | B | Spec silent; the code's own comment said otherwise. | RC81 | reading, then a repro. |
| 116 | stream | 2 | TypeScript, Python | A stream made from a read-once source gave different elements on the second read: 1, 2 then 3. | same | B | Spec silent on read-once sources. Same idea as row 114. | RC80 | the Lean model, then a repro. |
| 117 | stream | 2 | TypeScript | `take(2.5)` gave three elements, more than asked; `skip(2.5)` skipped three. | same | B | Spec silent on counts that are not whole numbers. Breaks the proved rule "exactly n". Same cause as row 109. | RC76 | the Lean rule, then a repro. |
| 118 | stream | 2 | TypeScript | `take` never told the source it was done, so a generator's clean-up did not run. | same | B | Spec silent on clean-up. | RC82 | reading, then a repro. |
| 119 | stream | 2 | Python | `cycle` of a stream with no end never gave an element: it read the whole stream first. | same | B | `cycle` is not in the spec. Holdout 2 says "Infinite streams don't hang", so A is arguable. | RC83 | reading, then a repro. |
| 120 | emitter | 2 | TypeScript | A listener that threw stopped the listeners after it, and the error came out of `emit`. | emitter commit, 24 Nov 2026 | A | SPEC: "Emit event to all listeners". Scenario S8: "Handler throws — others still run". B is arguable, since the spec does not mention errors. | RC84 | reading, then a repro. |
| 121 | emitter | 2 | TypeScript | The same function subscribed twice was one listener: called once, and one unsubscribe removed both. | same | B | Spec silent on subscribing the same function twice. Python and Go counted two. | RC85 | reading, then a repro. |
| 122 | emitter | 2 | TypeScript, Go | `off(event, handler)` did not find a handler registered with `once`; it still ran. | same | B | `off` is in the scenarios, not in the spec. | RC86 | reading, then a repro. |
| 123 | emitter | 2 | Python | A once-only listener that emitted its own event from inside was called again each time; also in `emit_async`. | same | A | SPEC: "Listen once, then auto-unsubscribe". | RC87 | reading, then a repro. The Lean rule "once is not called twice" is about one emit after another and would not have shown it. |
| 124 | emitter | 2 | Python | Unsubscribing after `off` left a ghost event with no listeners in `list_events`. | same | B | `list_events` is not in the spec. | RC88 | reading, then a repro. |
| 125 | emitter | 2 | Python | `emit_async` did not wait for async work handed back by a plain function; the work never ran. | same | B | `emit_async` is not in the spec. The same fault as in eleven other Python bricks. | RC11 | reading, then a repro. |
| 126 | emitter | 2 | Python | `emit_async` did not tell the wildcard listeners; `emit` did. | same | B | Neither is in the spec. | RC89 | reading, then a repro. |
| 127 | emitter | 2 | Go | Emitting an event named `"*"` called the wildcard listeners twice. | same | B | The wildcard is in the scenarios, not in the spec. | RC90 | reading, then a repro. |
| 128 | iterator | 2 | spec | Law 1 said filter after map equals map after filter. False: doubling 1, 2, 3 and keeping what is above 2 gives 4, 6; keeping first and doubling gives 6. | iterator commit, 24 Nov 2026 | L | Old law: "next(filter(map(it, f), g)) === next(map(filter(it, g), f)) (for compatible operations)". | RC91 | reading, then a counterexample checked by Lean. |
| 129 | iterator | 2 | spec | SPEC.md gives `hasNext`, `next`, `reset`; SCENARIOS.md gives `next()` returning `{ value, done }` with `range`, `generate`, `zip` and no `hasNext` or `reset`. TypeScript and Python built the first, Go the second. | same | L | Both read from the files as they stood. | RC92 | reading. |
| 130 | iterator | 2 | Go | No `hasNext` and no `reset`. | same | A | SPEC protocol: "hasNext() → boolean, next() → T, reset() → void". Go followed the scenarios instead. | RC92 | reading. |
| 131 | iterator | 2 | TypeScript, Python | Building a filter already read the source and called the predicate: a filter never used had eaten three of four elements. | same | B | Spec silent on when work is done. Scenario S6 and Python's own docstring say lazy. | RC93 | reading, then a repro. |
| 132 | iterator | 2 | TypeScript | `iteratorFrom` started its generator when built. | same | B | Same as row 131; scenario S4 "no computation until consumed". | RC93 | reading, then a repro. |
| 133 | iterator | 2 | TypeScript, Python | `take(2.5)` gave three elements; TypeScript's `drop(2.5)` dropped three; Python's crashed. | same | B | Spec silent on counts that are not whole numbers. Breaks the proved rule "never more than n". Same cause as rows 109 and 117. | RC76 | the Lean rule, then a repro. |
| 134 | iterator | 2 | TypeScript | A string with an emoji was cut into half-characters: "a😀b" gave four pieces. | same | B | SPEC: `iterator("abc") → character iterator`. A is arguable. | RC94 | reading, then a repro. |
| 135 | list | 2 | spec | Law 3 folded the running result as if it were a list. It cannot be written down in a typed language. | list commit, 24 Nov 2026 | L | Old law: "fold(lst, init, (a,x) => f(fold(a, init, g), x)) === fold(lst, init, (a,x) => g(a,x))". | RC95 | reading, then trying to state it in Lean. |
| 136 | list | 2 | TypeScript | A list could be written into: `list.head = 99` changed it. | same | A | SPEC purpose: "Immutable singly-linked list". Holdout 9: "Immutability verification". | RC96 | reading, then a repro. |
| 137 | list | 2 | TypeScript, Python | `take(2.5)` gave three elements and `drop(2.5)` dropped three. | same | B | `take` and `drop` are not in the spec. Same cause as rows 109, 117 and 133. | RC76 | reading, then a repro. |
| 138 | list | 2 | TypeScript, Python, Go | A list holding NaN was not equal to itself under the default comparison. | same | B | "equals(lst1, lst2, eqFn?)". Silent on NaN. Follows the level 0 rule, as rows 68 and 76. | RC43 | the Lean rule "a list equals itself exactly when its elements do", then a repro. |
| 139 | list | 2 | TypeScript | Two lists holding equal lists compared as different: the inner lists were compared by identity. | same | B | Holdout 8 names "equals with nested lists" without saying the answer. A is arguable. | RC97 | reading, then a repro. |
| 140 | list | 2 | Python | `==` and `hash` on a list of 20,000 elements ran out of stack; so did `equals` on lists holding long lists. | same | B | Spec silent on size. The module's own text promised loops "to avoid stack overflow on large lists". | RC98 | reading, then a repro. |
| 141 | lens | 2 | spec | SPEC.md gives `set(lens, obj, val)` and a setter `(obj, val)`; SCENARIOS.md gives `.set(val, obj)` and a setter `(val, obj)`, plus `prop`, `path` and `index`. Go ended up with both orders in one package. | lens commit, 24 Nov 2026 | L | Both read from the files as they stood. | RC99 | reading. |
| 142 | lens | 2 | spec | The custom lens of scenario S11 (read the number of items, write a separate count) does not read back what is set. The spec states no lens laws, so nothing said it should. | same | L | S11: "l.set(10, { items: [1, 2, 3] }) → { items: [1, 2, 3], count: 10 }", after which `get` gives 3. | RC100 | writing the lens laws in Lean. |
| 143 | lens | 2 | TypeScript | Setting a position outside the array damaged it: position 5 of two elements left three holes; -1 or 0.5 hung a stray property on the array. | same | B | Spec silent; `index` is in the scenarios only. | RC101 | the Lean rule for a position outside the list, then a repro. |
| 144 | lens | 2 | TypeScript | Setting -0 over 0 was skipped as "already there", so -0 did not read back. | same | B | Spec silent. Breaks lens law 1. | RC102 | the Lean law "you read back what you set", then a repro. |
| 145 | lens | 2 | Python | `key_lens` crashed when the dict held something that cannot be deep-copied (a lock). | same | B | Spec silent. | RC103 | reading, then a repro. |
| 146 | batch | 2 | Python | `batch_by` started every chunk at once and a failure did not stop the others. | owner decisions commit, 24 Nov 2026 | B | "Process in batches with concurrency control": silent on the default. Scenarios S7 and S9, TypeScript, Go and the proved rule say one at a time, stop at the first failure. Two existing tests asserted the old way and were changed. | RC104 | reading, then a repro; left open until the owner said "unify". |
| 147 | iterator | 2 | Python | An exhausted iterator raised `StopIteration`, which Python's own loops swallow: five asked, two given, no error. | same | B | SPEC: "next(exhausted) → ERROR". `StopIteration` is an error only on paper. Three existing assertions were changed. A is arguable. | RC105 | reading, then a repro; left open until the owner said "fix". |
| 148 | throttle | 1 | Python | Seen from inside the throttled function, two runs could be closer than the interval by the time between deciding to fire and running (29.93 ms on 30 measured). | same | B | S11: "at most once per interval". The proved rule is about a model where firing takes no time. | RC106 | a flaky test, here and on GitHub. |
| 149 | matcher | 2 | spec | SPEC.md gives `match(value).case(...).default(...)`, a match on one value; SCENARIOS.md gives `matcher().when(...).otherwise(...).build()`, a reusable function. TypeScript built the second, Python the first, Go both. | matcher commit, 24 Nov 2026 | L | Both read from the files as they stood. | RC107 | reading. |
| 150 | matcher | 2 | Python | A built-in function used as a test (`callable`, `any`) never matched: it was taken for a type, failed inside, and the failure was swallowed. | same | A | SPEC: "Predicate matching: `case(x => x > 0)`". | RC108 | reading, then a repro. |
| 151 | matcher | 2 | Python | `True` matched the type `int` and the value `1`; `1` matched `True`. | same | B | Spec silent. Follows level 0, where a boolean is not a number, as row 2. | RC109 | reading, then a repro. |
| 152 | matcher | 2 | Python, Go | A NaN value pattern did not fit NaN. | same | B | "Value matching: `case(5)`". Silent on NaN. TypeScript already matched. | RC43 | the Lean rule "a value pattern fits that value", then a repro. |
| 153 | matcher | 2 | Go | A value pattern of a kind Go cannot compare with `==` (a slice, a map) ended the program. | same | B | Spec silent on such values. | RC110 | reading, then a repro. |
| 154 | matcher | 2 | Go | `When` and `Otherwise` changed the builder they were called on, so matchers built from one shared start affected each other. | same | B | Scenario S9 "Immutable builder". The spec's law of immutability is about the matched value, not the builder. | RC111 | reading scenario S9, then a repro. |
| 155 | transformer | 2 | spec | SPEC.md gives functions (`transform`, `pipe`, `batch`, `parallel`, `map`); SCENARIOS.md gives a builder (`transformer().map().filter().reduce().tap().build()`). TypeScript built only the builder, Python the functions, Go some of each. | transformer commit, 24 Nov 2026 | L | Both read from the files as they stood. | RC112 | reading. |
| 156 | transformer | 2 | TypeScript, Go | A `tap` was handed the working list itself: one that sorted or wrote into it changed the result, and in TypeScript the caller's own input. | same | B | Scenario S4 "Tap for logging". Spec silent on a tap that writes. Follows the level 1 tap rule: the value passes through unchanged. | RC113 | the Lean rule "a tap changes nothing", then a repro. |
| 157 | transformer | 2 | Go | A batch function that appended to its chunk overwrote the caller's data. | same | B | Spec silent on shared memory. The same fault as row 111. | RC77 | reading, then a repro. |
| 158 | transformer | 2 | Python | `parallel` reported a failure as the work's own error for few items and as `TransformationError` for many. | same | B | Holdout 3 "Error propagation" does not say which. | RC114 | reading, then a repro. |
| 159 | transformer | 2 | Python | `parallel_async` with a limit of zero waited for ever. | same | B | Spec silent on a limit of zero. `parallel` already refused it. | RC115 | reading, then a repro. |
| 160 | transformer | 2 | Python | `parallel_async` refused a plain function. | same | B | Spec silent on whether the work is async. Same as row 112. | RC78 | reading, then a repro. |
| 161 | transformer | 2 | Python | Two chainables built from one read-once source ate each other's data. | same | B | Scenario S8 "Immutable builder". Same idea as rows 114 and 116. | RC80 | reading, then a repro. |
| 162 | transformer | 2 | Python | A batch size below 1 gave an empty result without a word in `chainable(...).batch` and `batch_parallel`, losing every item. | same | B | Spec silent on bad sizes. `batch` itself already refused them. | RC116 | reading, then a repro. |
| 163 | transformer | 2 | Python | `chainable(...).reduce` ignored a starting value of `None` given on purpose. | same | B | Spec silent. | RC117 | reading, then a repro. |
| 164 | matcher | 2 | Python | A test or guard that failed with an error counted as "does not fit" and the matcher moved on without a word. | matcher errors commit, 24 Nov 2026 | B | Spec silent. TypeScript and Go let the error out. Python's module text said this was on purpose; one existing test asserted it and was changed. | RC118 | reading, then a repro; left until the owner said "fix it". |
| 165 | matcher | 2 | TypeScript, Python, Go, Rust, lunna | Destructuring, which the spec lists, was built in no language. Built as shape patterns: a pattern for each part of a list or record. Binding the parts to names is not built. | shapes and parallel commit, 24 Nov 2026 | C | SPEC: "Destructuring: `case([a, b])`". A new part, added at the owner's word; not a fault in existing code. | RC119 | reading. |
| 166 | transformer | 2 | TypeScript, Go, Rust | `parallel`, which the spec lists, existed only in Python. Built in the other three. | same | C | SPEC: "`parallel(data, transformFn, concurrency) → list`". A new part, added at the owner's word. | RC120 | reading. |
| 167 | state-machine | 3 | spec | Scenario S5 writes into `m.context()` and expects the machine to see it. The spec calls the context mutable and does not say whether `context()` gives the machine's own data or a copy. TypeScript and Go give a copy, Python the machine's own. | state-machine commit, 24 Nov 2026 | L | S5: "m.context().ready = true; m.send(\"GO\").isOk() → true". | RC121 | reading. |
| 168 | state-machine | 3 | TypeScript | Names such as `toString` and `constructor` counted as defined states and events: `can("toString")` said yes, and an arrow to `"toString"` moved the machine into a state that does not exist. | same | A | SPEC: "Only defined transitions are allowed". | RC122 | reading, then a repro. |
| 169 | state-machine | 3 | TypeScript, Python | `can` said yes and `send` then failed, for an arrow pointing at an undefined state. | same | A | SPEC: "machine.can(event) → boolean (is this transition valid?)". | RC123 | the Lean rule "can and send never disagree", then a repro. |
| 170 | state-machine | 3 | Go | An arrow to an undefined state was taken: the machine moved there and every later event failed. | same | A | SPEC: "Only defined transitions are allowed". | RC123 | the Lean rule "stays in known states", then a repro. |
| 171 | state-machine | 3 | TypeScript, Python | An effect that failed left half a move behind: the exit effect had run on the context, or the state had changed with no notice, and the error escaped as an exception. | same | B | "machine.send(event, payload?) → Result<State, Error>". Silent on effects that fail. | RC124 | reading, then a repro. |
| 172 | state-machine | 3 | Go | A guard or effect that panicked left the machine locked for ever: every later call hung. | same | B | Spec silent on effects that fail. | RC125 | reading, then a repro. |
| 173 | state-machine | 3 | TypeScript, Python | No way to resume from a saved state. | same | A | SPEC: "Restorable: stateMachine(config, savedState) to resume". Scenario S11. | RC126 | reading. |
| 174 | state-machine | 3 | TypeScript | The context was copied through JSON: a date became text and NaN became null. | same | B | "Serializable: machine.toJSON()". Silent on what a copy may lose. | RC127 | reading, then a repro. |
| 175 | queue | 3 | TypeScript, Python, Go | `drain` came back while a message was still being handled, or was waiting to be tried again: "empty" looked only at the line, not at the message that had been taken off it. | same | A | SPEC: "drain resolves when all current messages are consumed". | RC128 | reading, then a repro. |
| 176 | queue | 3 | TypeScript, Python, Go | `clear` did not stop a message that was waiting for its retry: it came back, was handled again, and could end as a dead letter of a queue that had been cleared. | same | B | "queue.clear() → void". Silent on a message that is out. | RC129 | reading, then a repro. |
| 177 | queue | 3 | TypeScript, Python | A batch that went over `maxSize` left its first part in the queue and then failed. | same | B | "maxSize: if reached, push blocks (backpressure) or rejects". Silent on batches. | RC130 | reading, then a repro. |
| 178 | queue | 3 | TypeScript | A retry delay above about 24.8 days, or an endless one, retried after 1 ms. | same | B | Silent on limits. The same timer limit as in debounce, throttle, defer and scheduler. | RC32 | reading, then a repro. |
| 179 | queue | 3 | Go | There was no way to ask for no retries: `MaxRetries: 0` means "the default", so a message was tried 4 times. | same | B | "maxRetries: number (default 3)". Silent on how Go tells 0 from "not set". | RC131 | reading, then a repro. |
| 180 | queue | 3 | Python | A plain function that handed back a Future was counted as consumed at once; if the Future failed later, nothing was retried. | same | A | SPEC: "If handler throws: message retries after retryDelayMs". | RC11 | reading, then a repro. |
| 181 | queue | 3 | Python | Every consumed message was also kept for `async for`, whether anyone iterated or not: memory grew with every message for ever. | same | B | The spec has no iterator; it is a Python extra. | RC132 | reading, then a repro. |
| 182 | queue | 3 | Go | A failed message went to the back of the line, so it was consumed after the ones behind it; TypeScript and Python keep it at the front. Unified at the owner's word: it keeps its place and the line waits for its retry. | same | A | SPEC: "FIFO ordering — first pushed, first consumed". | RC133 | the Lean rule "keeps the order", then a repro. |
| 183 | worker | 3 | TypeScript, Python, Go | A killed worker started again on `start`. | same | A | SPEC: "Worker can be restarted after stop (not after kill)". | RC134 | the Lean rule "killed is final", then a repro. |
| 184 | worker | 3 | TypeScript, Go | `kill` did not abort the running task. TypeScript let it run on and counted it as completed after the kill; Go waited inside `Kill` until the task came back, however long, and counted it. | same | A | SPEC: "kill() aborts everything immediately". | RC135 | the Lean rule "killed is final", then a repro. |
| 185 | worker | 3 | Go | `Stop` cancelled the tasks that were running and then ran the waiting ones, already cancelled, instead of turning them away. | same | A | SPEC: "stop() finishes currently running tasks, rejects queued tasks". | RC136 | reading, then a repro. |
| 186 | worker | 3 | TypeScript, Python, Go | A lifecycle call in an unexpected state left someone waiting for ever: in Python and Go, `stop` on a worker never started did nothing and its queued tasks were never answered (Go: `Kill` too); in Go a task submitted while stopping was never answered; in TypeScript `kill` while stopping left `stop()` pending. Python also said "stopped" twice. | same | B | Spec silent on these orders of calls. | RC137 | reading, then a repro. |
| 187 | worker | 3 | TypeScript, Python | A concurrency of 0, a negative one or not-a-number meant no task ever ran and every submit waited for ever; in Python 1.5 raised a TypeError on `start`. | same | B | "concurrency: number (default 1)". Silent on bad limits. | RC138 | reading, then a repro. |
| 188 | worker | 3 | Python, Go | With a negative `retries` the task was never run: Python answered with an error holding nothing, Go answered Ok with an empty value. | same | B | "retries: number (default 0)". Silent on negative. | RC139 | the Lean rule "a task is tried at least once", then a repro. |
| 189 | worker | 3 | TypeScript, Python | A progress callback that threw lost the task: in TypeScript the error escaped as an unhandled rejection and the submit never answered; in Python it killed the processing loop, so every later task hung too. | same | B | "onProgress: (progress) → void". Silent on a callback that fails. | RC140 | reading, then a repro. |
| 190 | worker | 3 | Go | A task that panicked ended the whole program. | same | B | Spec silent on a task that crashes. | RC141 | reading, then a repro. |
| 191 | worker | 3 | Python | A plain function that handed back a coroutine was answered with the coroutine itself, un-run. | same | A | SPEC: "submit() ... returns promise that resolves when that task completes". | RC11 | reading, then a repro. |
| 192 | worker | 3 | Go | The per-task timeout held only for tasks that watch their context: a task that did not ran to its end and was answered Ok. | same | A | SPEC: "Timeout: per-task timeout, exceeded tasks are cancelled". | RC142 | reading, then a repro. |
| 193 | keeper | 4 | TypeScript, Python | Two keepers on one inbox tripped over each other: the second found a slip already taken, went to remove its file, which the first had removed, and crashed. Also changed, seen by reading and not reproduced: "taken" or "known" was told by comparing the log's length before and after, which a writer in between would make wrong; it is now decided inside the lock (all three). | same | B | SPEC: "One keeper". The lock orders writers on one disk; silent on two ingests at once. | RC143 | reading, then a repro. |
| 194 | keeper | 4 | TypeScript, Python, Go | The effect ran and succeeded, its result was not plain data and could not be written to the log, and the request stayed "started" as if the process had died; Python let a bare TypeError out. | same | B | SPEC: "its result is saved as done". Silent on a result that cannot be saved. | RC144 | reading, then a repro. |
| 195 | keeper | 4 | TypeScript, Python, Go | A lock that could not be taken for another reason (the folder is missing) was reported as "locked by another writer" after the full five seconds (TypeScript, Go), or as a bare OSError (Python). | same | B | SPEC: "gives up with a message that names the lock". Silent on other failures. | RC145 | reading, then a repro. |
| 196 | keeper | 4 | TypeScript, Python | An effect that handed back async work left the request "started": TypeScript did not wait for the promise, so a later failure was lost; in Python the coroutine was never run. | same | B | SPEC: "`effect` runs ... its result is saved as done, or its error as fail". Silent on async effects. | RC146 | reading, then a repro. |
| 197 | keeper | 4 | Go | An effect that panicked took the program down and left the request "started"; in Python and TypeScript an effect that throws is recorded as failed. | same | B | SPEC: "its error as fail". Silent on a panic. | RC141 | reading, then a repro. |
| 198 | result, option | 2 | Python | Each brick that builds on the result brick loaded its own copy of it, so each had its own `Ok` and `Err`: `is_err` from the result brick refused a state machine's or a worker's result with "expected a result, got Err". The same for the option brick's `Some` and `Nothing`. | same | A | SPEC of result: "A result is either Ok(value) or Err(error)". A result from one brick was not a result to another. | RC147 | the second outside user, then a repro. |
| 199 | result | 2 | Python | An `Err` was truthy, like any object, so `if machine.send(event):` read a refusal as a success. An `Err` is now a no and an `Ok` a yes, whatever it holds. | same | B | The spec says nothing of truth values. Changed at the owner's word; no existing test asserted the old behaviour. | RC148 | the second outside user. |
| 200 | keeper | 4 | Python, TypeScript, Go | `init` looked whether the log was there and then wrote it, through the same temporary file the writers use. Two programs that each did "create the log if it is missing" at the same moment: one crashed in every one of 300 rounds, and in 1 of 30 rounds here a request that had been acknowledged was missing from the log. `init` now makes the log appear whole or not at all and never replaces one; `open_log` (new) is "create if missing" done safely. | same | A | SPEC: "a log is never started over". A late `init` replaced a log that held a record. | RC149 | the third outside user (two bots started together), then a repro. Reproduced in Python; TypeScript and Go had the same lines and were changed by reading. |
| 201 | keeper | 4 | Python | `resolve(path, rules, id, who, "failed")` recorded the request as **done**: the fifth place was `done`, and the word "failed" became what was found. A person saying "it never landed" was written down as "it landed". The outcome must now be given by name (`done=` or `failed=`). | same | B | SPEC: "`resolve(path, rules, id, who, done or failed, at?)`", which reads as one argument. No existing test or example called it without the name. | RC150 | the third outside user (releases ended done after the operator said the publish never landed), then a repro. |
| 202 | toolbox | 5 | Python | A tool option the toolbox did not know was dropped without a word: `"wait": 200` for `"wait_ms"` gave three tries with no wait. Unknown options are now refused, naming the ones there are. | same | B | SPEC writes the option as `wait?`; the Python name is `wait_ms`. Silent on unknown options. | RC151 | the third outside user (a timing probe), then a repro. |
| 203 | keeper | 4 | Python, TypeScript, Go | The program that asked could `resolve` its own stuck request: call it failed, or done, and move on, with no one having looked. Refused now as "self resolve". | same | B | SPEC: "a person calls `resolve`". Silent on who may not. No existing test or example resolved as the asker. | RC152 | the third outside user (a probe), then a repro. |
| 204 | keeper | 4 | Python, TypeScript, Go | A writer that was killed, but not yet collected by its parent (a zombie), counted as alive: its lock was never cleared, and every other writer on the log waited for ever. A zombie still answers "are you there?" but runs nothing and holds nothing; it is now seen as dead, where the system says so (Linux /proc). | same | A | SPEC: a lock "whose owner was a process on this machine that is no longer running" is reported at once and can be cleared. A zombie is no longer running. | RC153 | writers in three languages on one log, killed at random (scripts/mixed_writers.py): all of them hung; then a repro with one zombie. |
| 205 | keeper | 4 | Python, TypeScript, Go | The lock was created empty and its owner written into it after: a writer killed in between left a lock that said nobody, which no program could tell from a live one, so it needed a person. And `clear_dead_lock` took a file of its own with no owner in it: a clearer killed in the middle stopped every clearing after it. Both files now appear with their owner in them or not at all (written aside, then linked into place); what a killed writer leaves of its own file is swept away by the next clearing. | same | A | SPEC: a lock left by a dead process "is reported at once" and can be cleared. One that said nobody could not be. | RC154 | the release bot example failed once in about ten runs on a lock that said nobody; reasoning about the gap, then a test for each case. The empty lock itself was not caught in the act: 400 random kills left none. |
| 206 | toolbox | 5 | Python, TypeScript, Go | `stuck()` listed every started call, also one another live program was running right now: two programs on one log raised false "a person has to look" alarms about each other's calls, and a repeatable call another live program was running was closed and asked again under it, so it ran twice. The keeper now leaves a note beside the log while an action runs, naming the process (`keeper.running`), and the toolbox leaves out calls a live process is running. | same | A | SPEC: `stuck()` gives the "calls left started with no outcome: the process died while the tool ran". A live one had not died. | RC155 | the fourth outside user (two desks on one log, 8 false alarms in three runs), then a repro with a second process. |
| 207 | keeper | 4 | Python | The toolbox and the kept machine each loaded their own copy of the keeper, each with its own `KeeperError`, so `except keeper.KeeperError` missed an error raised through another brick's copy. One class is now shared by every copy, as was done for the result classes (row 198). | same | A | SPEC: errors are `keeper.KeeperError`. There were three. | RC156 | the fourth outside user (a traceback named `toolbox_keeper.KeeperError`), then a check that the copies differed. |
| 208 | option | 2 | Python | `Nothing` was truthy, like any object, so `if cache.get(key):` read a miss as a hit. `Nothing` is now a no and `Some` a yes, whatever it holds, as was done for `Err` and `Ok` (row 199). | same | B | The spec says nothing of truth values. Changed in line with the owner's word on row 199; no existing test asserted the old behaviour. | RC157 | writing the cache check (an `if` on a miss took the hit branch). |
| 209 | store | 3 | Python | Concurrent updates were lost: the store had no lock, and four threads each adding 1 twenty thousand times lost 9,600 to 17,900 of the 80,000 updates. Every change now holds a reentrant lock. | same | A | SPEC: "Thread-safe: concurrent updates are serialized". | RC158 | reading, while writing the store's rules, then a repro. |
| 210 | store | 3 | Python | No history limit, although the spec describes one: the undo history grew without end. `store(initial, max_history=n)` added. | same | C | SPEC: "configurable max history size". | RC159 | reading, while writing the store's rules. |
| 211 | store | 3 | Go | A transaction that calls `Set` or `Update` on the same store waits for ever: `Transaction` holds the lock while the function runs, and the lock is not reentrant. The code's comment said such calls were fine. **Not fixed:** the comment now says to change the state through the pointer only; making nested calls work changes how a Go transaction is written. | the comment | A | SPEC: "Transaction: multiple updates within fn → single subscriber notification at end". | RC160 | reading, while writing the store's rules, then a repro (it hung). |
| 212 | middleware | 3 | Go | A layer or the handler that panicked took the panic up to the caller of `Run`, instead of stopping the chain with an error. `Run` now recovers it and gives `ErrPanicked`. | same | A | SPEC: "If middleware throws, chain stops, error captured". | RC161 | reading, while writing the middleware's rules, then a repro. |
| 213 | pipeline | 3 | Python | A retry count below zero ran the stage no times and `run` crashed with `UnboundLocalError` instead of giving a result. It now counts as no retry. | same | A | SPEC: "If any stage fails: pipeline stops, returns PipelineError". | RC162 | reading, while writing the pipeline's rules, then a repro. |
| 214 | pipeline | 3 | Python, TypeScript | Pipelines built from one builder shared their listeners: a listener on one pipeline heard the runs of another. Each built pipeline now has its own (Go already did). | same | A | SPEC: "Pipeline is immutable — .stage() returns a new pipeline". | RC163 | reading, while writing the pipeline's rules, then a repro in both. |
| 215 | pipeline | 3 | Go | A stage that panicked took the panic up to the caller of `Run`, and nothing was rolled back. The stage now fails with `ErrPanicked`, and the completed stages are rolled back. | same | A | SPEC: "If any stage fails: pipeline stops, returns PipelineError" and "Rollback: on failure". | RC161 | reading, while writing the pipeline's rules, then a repro. |
| 216 | pipeline | 3 | Go, TypeScript | The three languages read odd retry counts differently: in Go one below zero gave three tries (retry's own default); in TypeScript 1.5 retried twice. Now a count is rounded down and one below zero counts as none, in all three. | same | B | SPEC: "Retry: stage retries N times before declaring failure", silent on N below zero or not whole. | RC164 | reading, while writing the pipeline's rules, then a repro in each. |
| 217 | pipeline | 3 | Python | A timeout of 0 failed every call at once; in TypeScript and Go 0 means no timeout. Python now does the same. | same | B | SPEC: "timeout?: number (per-stage timeout)", silent on 0. | RC165 | reading, while writing the pipeline's rules, then a repro. |
| 218 | pipeline | 3 | Python, TypeScript | A rollback is given the stage's input and **output**; the spec, and Go, give it the input and the **error**. **Not fixed:** changing it breaks every rollback written to undo what a stage produced, which is what the output is for; the owner's call. | — | A | SPEC: "rollback?: (input, error) → void". | RC166 | reading, while writing the pipeline's rules. |
| 219 | router | 3 | Go | Path patterns were matched loosely: the path was split on `/` and empty parts dropped, so `/users/42/`, `users/42` and `/users//42` all fitted `/users/:id`. Python and TypeScript match the text exactly. Go now does too. | same | B | SPEC: "'/users/:id' extracts { id: '123' } from '/users/123'", silent on other spellings. | RC167 | reading, while writing the router's rules, then a repro. |
| 220 | router | 3 | TypeScript | A `*` in a path pattern was not escaped, so `/a*/:id` was read as a regex and fitted `/aaa/9`. | same | A | SPEC: path patterns are their own kind, apart from regex. | RC168 | reading, while writing the router's rules, then a repro. |
| 221 | router | 3 | TypeScript, Go | A parameter's name was read differently: TypeScript stopped at `_` (`:user_id` was `user` then the text `_id`); Go took the rest of the segment (`:name.json` was the parameter `name.json`). Both now read it as Python does. | same | B | SPEC: silent on names. | RC169 | reading, while writing the router's rules, then a repro in each. |
| 222 | router | 3 | Python, TypeScript, Go | Regex groups came out differently: Python and TypeScript gave a named group twice (also as `_<position>`); Go gave no unnamed group, and an unused named one as an empty string. Now named groups by name, the others as `_<position>`, unused ones left out, in all three. | same | B | SPEC: silent on how groups become parameters. | RC170 | reading, while writing the router's rules, then a repro in each. |
| 223 | router | 3 | Go | `Match` left out the fallback, while Python's and TypeScript's `match` give it. Now it gives it. | same | B | SPEC: "router.match(input) → Result<{ handler, params }, NoMatch>" and "Fallback handles unmatched inputs". | RC171 | reading, while writing the router's rules, then a repro. |
| 224 | router | 3 | Go | A handler or a predicate that panicked took the panic up to the caller of `Handle`. A handler's panic now gives `ErrPanicked`; a predicate's means the route does not fit, as in Python and TypeScript. | same | A | SPEC: "router.handle(input) → Result<output, Error>". | RC161 | reading, while writing the router's rules, then a repro. |
| 225 | router | 3 | Python, TypeScript | No way to mount a router in a router (Go had `Mount`). `mount(prefix, router)` added. | same | C | SPEC: "Composable: routers can be nested — mount sub-router at a prefix". | RC172 | reading, while writing the router's rules. |
| 226 | router | 3 | Python, TypeScript, Go | No parameter checks in any language. Added: Python `route(pattern, handler, params={'id': check})`, TypeScript `route(pattern, handler, { id: check })`, Go `PathWith` and `RegexWith`; a parameter that fails its check means the route does not fit, and the next is tried. | same | C | SPEC: "Route validation: params can have validators (e.g., id must be numeric)". | RC173 | reading, while writing the router's rules. |

## What kind of fault the reading-found ones are (24 Nov 2026)

140 of the first 199 items were found by reading the code, not by a Lean rule or a test (the rows since then say how each was found). Each of those 140 is sorted here by what could have caught it. The sorting is a judgement, made row by row by the reviewer who found them; it changes no code. Its use: the "rule" rows are the ones worth turning into Lean rules, because there the model was too small.

| Kind | Count | What it means | Rows |
|---|---|---|---|
| rule | 44 | The model could have stated it and did not. A candidate for a Lean rule. | 8, 13, 15, 26, 61, 63, 69*, 79, 82, 84, 85, 92, 93, 95, 96, 97, 98, 105, 118, 119, 120, 121, 122, 123, 124, 126, 127, 131, 132, 146, 158, 159, 162, 164, 171, 175, 176, 177, 185, 186, 187, 189, 192, 194 |
| quirk | 70 | A trap of one language: an un-run coroutine, a timer that overflows, a panic, NaN, shared memory. Not worth modelling; caught by the list of root causes and a test per brick. | 6, 7, 9, 10, 12, 14, 17, 18, 20, 22, 23, 24, 25, 28, 30, 38, 62, 64, 65, 66, 68*, 70*, 71*, 72*, 75, 76, 77, 80, 81, 83, 87, 88, 90, 91, 100, 102, 104, 106, 107, 110, 111, 112, 115, 125, 134, 136, 137, 139, 140, 145, 147, 150, 151, 153, 154, 157, 160, 161, 163, 168, 172, 174, 178, 179, 180, 181, 190, 191, 196, 197 |
| spec | 16 | The spec contradicted itself or stated a law that is false. Found by reading both files; writing the law in Lean also finds the false ones. | 11, 27, 74, 78, 89, 94, 99, 108, 113, 128, 129, 135, 141, 149, 155, 167 |
| missing | 8 | A part the spec lists was not built, or a default differed. A checklist, not a proof. | 16, 31, 73*, 103, 130, 165, 166, 173 |
| world | 2 | The outside world misbehaving: a file already removed, a folder that is not there. An assumption to name and test. | 193, 195 |

Of the 44 "rule" rows, 10 are in the five bricks an agent uses first (gate, state-machine, queue, worker, keeper): 171, 175, 176, 177, 185, 186, 187, 189, 192, 194. Those are the first candidates. All ten have now been looked at: eight have rules in Lean and two (189, 192) stay with tests. Rows 171 (state-machine: half a move) and 194 (keeper: left started without a death) got theirs last. Since then rows 185, 186 and 187 (worker: a stop that disturbed running tasks, callers left waiting, a limit of zero) have their rules in Lean too; rows 189 and 192 (a failing callback, a timeout that must hold) would need callbacks and time in the model and stay with tests only. Rows 175, 176 and 177 (queue: `drain`, `clear`, the batch) have their rules in Lean, in a second queue model; writing it found one thing reading had not, recorded in the queue spec and left for the owner: under a size limit the queue can hold one message more, the one that came back for its retry. Some rows in "rule" are already covered by a rule proved since (for example the retry limit of zero, row 13); the sorting says what kind of fault it was when found, not what is still open.

### The other 34 "rule" rows, looked at one by one (25 Nov 2026)

The ten in the agent bricks are dealt with above. These are the 34 at levels 1 and 2. Looked at again, most do not need a new rule: the rule was written when the fault was fixed, or the fault is about something the model does not have.

| What became of it | Count | Rows, and the rule or the reason |
|---|---|---|
| A rule already says it | 15 | 13 `retry_limit_zero_attempts`; 61 `defer_runs_once_at_the_delay`; 63 `defer_cancel_in_time`; 69 `result_fold_picks_the_case` (the error comes out as it is); 79 `validator_or_keeps_every_message`; 82 `breaker_success_resets_the_count`; 84 `breaker_reset_closes`; 93 `fetcher_fallback_decides_after_failure`; 95 `pool_acquire_keeps_it_sound`; 96 `pool_release_of_nothing_changes_nothing`; 97 `pool_makes_one_while_there_is_room`; 105 `repeating_runs_are_evenly_spaced`; 121 `emitter_calls_listeners_in_order`; 122 `emitter_unsubscribed_is_never_called`; 146 `batch_stops_at_the_first_failure` |
| A rule was added now | 2 | 26 filter: the test is called once per element (`filter_calls_the_test_once_per_element` and two more); 164 matcher: a test that fails ends the match (`matcher_a_failed_test_ends_the_match` and two more) |
| Outside the model: stays with tests | 14 | 8 and 118 (a clean-up: the models have none); 15 and 162 (a negative wait, a size below one: the models start at whole numbers and at one); 85 (two calls at the same moment: the breaker's model is one call at a time); 92 (requests still sent after the answer: the model stops at the answer); 119 (a stream with an end: the model's streams have none); 120 and 123 (a listener that fails, or emits from inside: listeners are names in the model); 124 (the list of events); 131 and 132 (when the source is read: the model's iterator is a list); 158 (which kind of error); 159 (a limit of zero: the worker's rule `worker_a_limit_of_zero_runs_nothing` says why) |
| A rule was added on 25 Nov 2026, later the same day | 3 | 98 pool: the model now follows a pool to its closing (`pool_release_after_close_destroys`, `pool_closed_and_all_back_destroys_everything` and seven more). 126 and 127 emitter: the model now has listeners of every event (`emitter_wildcard_hears_every_event`, `emitter_nobody_is_called_twice` and two more). The new tests found no new fault: all three had been fixed when they were found. |

So of the 44 "rule" rows in all: 28 now have a rule (15 that had one, 8 in the agent bricks, 5 here), 16 stay with tests because the model does not reach them, and none is open. The first count overstated what Lean could add: for a third of these rows the honest answer is that the model stops short of the fault.

Not counted as errors: on 24 Nov 2026 the owner asked for validator to be unified. The missing parts were added in TypeScript (stop-at-first, or, map), Python (collect-all as a list, message from the value) and Go (Map). These are new parts (class C work), not faults, and no existing test was changed.

Also added and not counted as errors, 25 Nov 2026: the kept-machine brick (level 5, Python only so far): a state machine whose accepted events are recorded in a keeper log, so a restart finds it where it was. Five Lean rules on the state-machine's own model.

Also added and not counted as errors, 25 Nov 2026: the toolbox brick (level 5, Python only so far). Two outside users each wrote the same glue on top of the keeper; this is that glue as a brick: one request per key, the whole story of each call, and running what is allowed a few at a time. Seven Lean rules, taken from the keeper's and the worker's.

Also added and not counted as errors, 24 Nov 2026: the keeper's `act` takes a number of attempts (Python `attempts`, TypeScript `tries`, Go `ActWith`). The first outside user had to wrap a retry around its effect by hand, because a retry around `act` is always refused. A new part, with four Lean rules; no existing test was changed.

Also added and not counted as errors (new parts, so that every language has both limits): TypeScript `attemptTimeout`, `fallbackFn` and `fallback()`; Python `total_timeout`.

A test loosened and then restored, 24 Nov 2026: the Python throttle test `test_spec_s11_firings_are_never_closer_than_the_interval` was flaky (two firings 29.93 ms apart on a 30 ms interval) and was first given 1 ms of slack. At the owner's word the code was fixed instead (row 148): the interval is now counted from the moment the function comes back, and the test is strict again. With a slow function the throttle is therefore a little slower than before: interval plus the time the function takes.

A test changed, 24 Nov 2026: the Rust timeout test `work_that_panics_ends_the_call` used a 500 ms limit. With `RUST_BACKTRACE` set, printing the panic's backtrace can take longer, and the call then reported "timed out", correctly by the clock. The limit in the test is now 30 s. This explains the one-off Rust failure noted earlier.

A test changed, 24 Nov 2026: the Rust level −1 probe `c6_concurrency` expected a thread that sleeps 30 ms to finish after one that does not sleep. On a busy machine the second thread once took longer than that to start, and the test failed (1 run; 8 reruns passed). The sleep in the test is now 400 ms. Nothing but the test changed.

Running figures with these one hundred and fifty-three: 226 items; A 83, B 118, C 6, L 19; 173 distinct root causes.
