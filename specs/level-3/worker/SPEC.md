# SPEC: worker

## Purpose
Long-running async task processor with lifecycle management. The "background job" cell — starts, runs, reports progress, and can be stopped gracefully.

## Composed From (Level 2)
- `stream` — process incoming work items
- `result` — task outcomes
- `emitter` — progress and lifecycle events
- `circuit-breaker` — self-protection on repeated failures

## Interface (pseudocode)
```
worker(taskFn, options?) → Worker

Options:
  concurrency: number (default 1)
  retries: number (default 0)
  timeout: number (optional, per-task)
  onProgress: (progress) → void

worker.start()             → void
worker.stop()              → Promise<void>  (graceful — finish current, don't start new)
worker.kill()              → void            (immediate — abort current)
worker.submit(task)        → Promise<Result<T, E>>
worker.status()            → 'idle' | 'running' | 'stopping' | 'stopped'
worker.metrics()           → { completed, failed, pending, avgDuration }
worker.on(event, fn)       → unsubscribe

Events: 'task:start', 'task:complete', 'task:error', 'worker:start', 'worker:stop'
```

## Behavior
- start() begins processing submitted tasks
- submit() queues a task, returns promise that resolves when that task completes
- stop() finishes currently running tasks, rejects queued tasks
- kill() aborts everything immediately
- Concurrency: processes up to N tasks simultaneously
- Retry: failed tasks retry up to N times before returning error
- Timeout: per-task timeout, exceeded tasks are cancelled
- Metrics track throughput and error rates
- Worker can be restarted after stop (not after kill)
- Submit before start: tasks queue and process when started
