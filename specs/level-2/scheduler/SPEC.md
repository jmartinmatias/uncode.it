# SPEC: scheduler

## Purpose
Manage a queue of deferred work with priority and timing control. The "work orchestrator" protein — decides what runs when.

## Composed From (Level 0-1)
- `defer` (Level 1) — delayed execution
- `throttle` (Level 1) — rate limiting
- `race` (Level 1) — timeout management
- `guard` (Level 1) — priority validation
- `loop` (Level 1) — drain queue

## Interface (pseudocode)
```
scheduler(options?) → Scheduler

Options:
  concurrency: number (default 1 — sequential)
  rateLimit: { max: number, intervalMs: number } (optional)

scheduler.schedule(fn, options?) → Promise<result>
  Task options:
    priority: number (default 0, higher = sooner)
    delayMs: number (default 0)
    timeoutMs: number (optional)

scheduler.pause()    → void     (stop processing, keep queue)
scheduler.resume()   → void     (restart processing)
scheduler.drain()    → Promise  (wait for all tasks to complete)
scheduler.clear()    → void     (drop all queued tasks)
scheduler.size()     → number   (queued + running)
scheduler.pending()  → number   (queued only)
```

## Behavior
- Tasks execute in priority order (highest first), FIFO within same priority
- `schedule` returns a promise that resolves when THAT task completes
- Delayed tasks enter the queue after delayMs expires
- Rate limit: at most `max` tasks start per `intervalMs`
- Concurrency: at most N tasks run simultaneously
- `pause` stops dequeuing — running tasks continue, new tasks queue
- `resume` restarts dequeuing
- `clear` drops queued tasks (their promises reject), running tasks continue
- Task timeout: if task exceeds timeoutMs, it's cancelled and promise rejects
- Empty scheduler.drain() resolves immediately
- Composable: scheduler.schedule wraps any async function
