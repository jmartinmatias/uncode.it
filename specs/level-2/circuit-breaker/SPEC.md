# circuit-breaker — Fault Tolerance

## Core Operations

#### `circuitBreaker(fn, options) → fn`
Wrap function with circuit breaker.
```
circuitBreaker(fetchAPI, { failureThreshold: 5, timeout: 60000 })
```

#### States: closed → open → half-open → closed

#### Options
- `failureThreshold: n` — open after n failures
- `successThreshold: n` — close after n successes in half-open
- `timeout: ms` — when to retry (half-open). **In Python this is seconds:** `timeout=60.0`, not 60000, which would keep the breaker open for 16 hours; `failure_timeout` too

## Holdout Scenarios
1. Closed (normal): requests pass through
2. Open (broken): requests fail fast
3. Half-open: test single request
4. State transitions
5. Reset on success

## Rules proved in Lean, and what the code is held to (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section breaker: 12 theorems about a model. In the model time is a number that only goes up, and calls happen one at a time. The code in each language is tested against the rules; it is not itself proved.
- **A closed breaker lets the call through.**
- **An open breaker whose wait is not over refuses the call: the work is not run and nothing changes.**
- **Once the wait is over, the next call is let through as a trial.**
- **A success while closed wipes the count: only failures in a row count.**
- **A failure below the limit leaves it closed, with one more counted. The failure that reaches the limit opens it, at the time of that failure.**
- **One failed trial reopens it and the wait starts again.**
- **Enough good trials close it, with nothing counted; too few leave it half-open.**
- **Reset closes it from any state, with nothing counted.**
- **A closed breaker has always seen fewer failures in a row than the limit.**
- **The promise of the brick: from a closed breaker, enough failures in a row always open it, whenever they happen.**

Outside the model, and fixed by each implementation (TypeScript, Python, Go):
- **In half-open, one trial at a time.** Other calls are refused as if the breaker were open ("Half-open: test single request"). Before, every call that arrived during half-open ran.
- **A call that started before the breaker changed state is not counted afterwards.** Its result is passed on. Before, a slow call from the closed period that finished during half-open closed the breaker without any trial.
- **TypeScript:** a limit that is not a number, or below 1, counts as 1; a wait that is not a number, or below 0, counts as 0. Before, a NaN limit made a breaker that never opened.
- **Go:** a panic in the work counts as a failure and is passed on. So does work that ends its goroutine (`runtime.Goexit`, 25 Dec 2026); before, such a trial blocked the breaker for good.
- **A callback that fails changes nothing**, neither the breaker nor the answer of the call. By the time it is called the state and the counts are already the new ones, so it may look at the breaker or use it. Its error is dropped (Python: logged).
- **A trial whose work never ends keeps the breaker half-open**, and every other call is refused. Put a timeout around the work. Python: work that is interrupted, or dropped before its first step, ends the trial and is not counted.

Still different between languages, not changed:
- **Python also keeps a time window**: a failure older than `failure_timeout` (10 s by default) is forgotten. Since 24 Nov 2026 a success also wipes the count there, as the rules say; the window remains as an extra.
- **Python reads the wall clock** (`time.time()`), which can jump; TypeScript takes a clock as an option, Go uses its own.
- **Python tells the listener "closed, closed"** when a closed breaker is reset; the others say nothing.
- **Forcing open a breaker that is already open** starts the wait again in Python and Rust, not in TypeScript.
- **Python has no lock**: one breaker shared by several threads is not safe.
- **The scenarios use another style**: `cb(x)` returning a result that never throws, `cb.state()`, `resetTimeMs`. Every implementation throws or returns an error instead and names the wait `timeout`. Read the scenarios for the behaviour, not the spelling.

Rust and lunna hold the machine itself, with time handed in as a number. In Rust `call` borrows the breaker exclusively, so two calls in flight at once cannot be written.
