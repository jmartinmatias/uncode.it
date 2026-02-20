# SPEC: pool

## Purpose
Limit concurrent execution. Run up to N async tasks at a time, queuing the rest. The "resource manager" protein — prevents overwhelming external services or exhausting system resources.

## Composed From (Level 0-1)
- `race` (Level 1) — detect first completion in active set
- `split` (Level 1) — fan-out to workers
- `join` (Level 1) — collect results
- `defer` (Level 1) — queue management
- `loop` (Level 1) — drain the queue

## Interface (pseudocode)
```
pool(concurrency) → Pool

pool.run(fn)         → Promise<result>   (submit a task, get result when done)
pool.map(fn, items)  → Promise<results[]> (process items with limited concurrency)
pool.drain()         → Promise<void>     (wait for all queued tasks to complete)
pool.size()          → number            (currently running tasks)
pool.pending()       → number            (queued, waiting tasks)
pool.clear()         → void              (drop queued tasks, running continue)
```

## Behavior
- At most `concurrency` tasks run simultaneously
- When a task completes, the next queued task starts immediately
- `run` returns a promise that resolves when THAT specific task completes (not when pool drains)
- `map` is sugar for: submit all items, return results in order
- Results from `map` preserve input order (regardless of completion order)
- If a task throws: its promise rejects, other tasks unaffected
- `drain` resolves when all submitted tasks (running + queued) complete
- `clear` drops queued tasks (their promises reject with CancelledError), running tasks continue
- Pool is reusable — can submit tasks after drain
- Composable: pool.map(fn, items) works like batch but with true concurrency control
