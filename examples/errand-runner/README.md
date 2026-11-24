# Errand runner: the first program written with the bricks from outside

An AI agent drops errands in a folder. Small ones run; big ones wait for a person's signed approval. Each errand's effect on the outside world (here: one line appended to a file) happens at most once, even if the program is stopped and started again.

```bash
python3 -B examples/errand-runner/test_errands.py
```

The test works in a new temporary folder and makes its own test key there. It shows: a small errand runs; a big one waits until approved; a denied one never runs; running again repeats nothing; an effect that fails twice then succeeds ends done; five slow errands never run more than two at once; a program killed in the middle of an errand does not redo it, and a person resolves it.

Bricks used: keeper (level 4) for the inbox, the log and at-most-once; gate (level 3), through the keeper, for the rules and the signed approval; worker (level 3) for two at a time; retry (level 1) around the effect.

## Where this came from

On 24 Nov 2026 the library was handed to a developer who had never seen it (an AI agent with no knowledge of how it was built), with the task above and the repository read-only. This program is what came back, unchanged except for where it finds the bricks and where it keeps its work folder. Nothing it ran contradicted a rule of a brick. What it had to find out the hard way is below; each point is now written where it was missing.

## What an outside user has to know

1. **Retry goes inside the effect, never around `act`.** Once `act` has recorded a failure, the gate never lets that request start again. A worker or queue that retries `act` gets "that request is failed, not allowed", and the real error is only in the log. Put the level 1 `retry` around the work inside the effect, as `errands.py` does.
2. **That weakens "at most once" to "at most once, if a failed attempt changed nothing".** A retry inside the effect runs the work again. The author of the effect has to make sure a failed attempt left the world as it was. No brick can promise that for you.
3. **`act` blocks; the worker is async.** Call it with `await asyncio.to_thread(keeper.act, ...)`. Called directly inside the worker's task it runs one at a time whatever the limit says (measured: 2 at once with the thread, 1 without).
4. **`act` raises when it refuses** (the request is waiting, denied, already started, done or failed). `{ok: False, reason}` means only that the effect itself failed.
5. **There is no "run everything allowed".** Ask `requests` and keep those whose status is `"allowed"`; `pending` also holds the waiting and the started ones.
6. **A slip's id is not the request's id.** To follow an errand from `submit` to the log, match `request["data"]["slip"]` against the slip id.
7. **Two identical slips in the same second are one slip.** A slip is named after its content, and the content includes the time to the second. To ask for the same thing twice, put something different in `data`.
8. **Slips are taken in by name, not by the time they were asked.** The order of requests in the log is not the order of asking; `data["asked_at"]` keeps that.

## Not solved here

- **A death in the middle needs a person.** If the process dies after the effect and before "done" is written, the errand stays started and only `resolve` moves it. That is the keeper's promise, not a gap in this program.
- **The queue brick is not used.** Worker, retry and keeper were enough. Queue's own retry has the same problem as point 1.
