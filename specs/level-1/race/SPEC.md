# SPEC: race

## Purpose
Run multiple async functions concurrently: first one to complete wins. The "competitive execution" primitive. Useful for timeouts, fallbacks, and redundant calls.

## Interface (pseudocode)
```
race(fn1, fn2, ..., fnN) → function(input) → Promise<result>

Where:
  fn1..fnN: A → Promise<B>
  result: the resolved value of whichever fn resolves first
```

## Behavior
- Starts all functions concurrently with the same input
- Returns a promise that resolves with the first fn to complete (resolve or reject)
- If the first to settle is a rejection, race rejects
- Remaining functions continue to execute (they are not cancelled): but their results are ignored
- Optional: race.settled(fn1, fn2, ...): waits for first successful resolution, ignoring rejections
- Empty race (no functions): rejects with TypeError
- Single function: equivalent to calling that function directly
- Composable: race(fn1, fn2) returns a function, pipeable

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **The first to finish wins, result or error.** The plain race does not wait for a success: an error that arrives first is the outcome.
- **The winner is one of the functions, with its own outcome.** Nothing is invented, and nothing else finished before it.
- **The race ends exactly when something finishes.** If no function ever finishes, the race never ends. Put a timeout around a race that must end.
- **The losers are not cancelled.** They keep running and their results, or failures, are ignored. (Go: RaceWithContext cancels them.)
- **A race of one is that function.**
- **Settled: the first success wins**, whatever the others do: fail before it, fail after it, or never finish.
- **Settled fails only when every function has finished and failed**, and then with the last failure to arrive, as it is.
- **Settled never ends** when nothing succeeds and at least one function never finishes.
- **Whatever a function returns is waited for**: a plain function that returns a promise or coroutine is run to its end.
- When several finish in the same instant, any of them may win.
- Go: a function that panics finishes with an error that says so. Its goroutine is its own, so nobody else could recover the panic.

## Outside the model, and fixed by each implementation (25 Dec 2026)
- A function whose own work was cancelled counts as failed (Python).
- A race that its caller gives up on, by a timeout say, leaves its functions running, and nothing they do later is reported (Python).
- A loser that never ends does not keep the winner's result in memory (Python).

### Still different between languages, not changed
- **Python: when a function gives back a Task and the program is busy at the moment it ends**, a coroutine that ended a little later can still win.
