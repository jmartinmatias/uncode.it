---
reviewed: 2026-03-27
---

# Queue — Reasoning Pattern

## Pattern
Buffering work between production and consumption — decoupling when problems are identified from when they're solved.

## Structure
```
Given: Work items produced at a different rate than they can be consumed
Apply: Buffer them in a FIFO queue; producers add freely, consumers process at their own pace
Yield: Smooth throughput despite bursty input, with guaranteed delivery and graceful failure handling
```

## When to Use
- When work arrives faster than it can be processed (burst absorption)
- When the producer shouldn't have to wait for the consumer to finish
- When failed processing should be retried automatically
- When you need to decouple "identifying a task" from "completing a task"

## How It Works
1. Producer pushes work items into the queue
2. Consumer pulls items one at a time, in order (FIFO)
3. If processing fails: retry after a delay, up to a maximum number of attempts
4. If all retries exhausted: move to the dead-letter queue for manual inspection
5. Pause/resume: temporarily stop consumption without losing queued items
6. Drain: wait for all current items to be processed before proceeding

## Example
You're a senior engineer doing code reviews for a team of 8.

- Developers submit PRs throughout the day (producers). You review them when you have focus time (consumer).
- **Push:** 5 PRs come in during a meeting. They queue up — none are lost.
- **Consume:** After the meeting, you review them one at a time in submission order.
- **Retry:** PR #3 has unclear context. You push it back with questions (retry). When the developer responds, it re-enters the queue.
- **Dead letter:** PR #7 has been bounced back 3 times with no resolution. Move it to "needs synchronous discussion" (dead-letter queue) for a pairing session.
- **Pause:** You're on vacation. Queue pauses — PRs accumulate but aren't lost.
- **Resume:** Back from vacation. Resume consumption, process the backlog.
- **Drain:** Before the release, drain the review queue — wait until all pending reviews are complete.

## Failure Modes
- Unbounded growth: producers outpace consumers indefinitely, queue grows without limit
- Head-of-line blocking: one stuck item blocks everything behind it
- Lost messages: items disappear from the queue due to crashes (no persistence)
- Retry storms: aggressive retries amplifying the load on an already-struggling consumer
- Stale items: items sitting in the queue so long they're no longer relevant when consumed

## Composes With
- **List** — The underlying data structure for queue storage
- **Result** — Processing returns Ok or Err; Err triggers retry or dead-letter
- **Scheduler** — Schedule retry delays and consumer polling intervals
- **Circuit breaker** — If the consumer keeps failing, circuit-break to prevent retry storms
- **Emitter** — Emit events on push, consume, retry, dead-letter, drain
- **Worker** — Workers consume from the queue, processing items with concurrency control

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`queue_*`) about a model; implementations are tested against them.
- **Every job ends in exactly one tray: done, or set aside.** None is lost, none is in both.
- **First come, first served.**
- **Each job is tried at least once and never more than the limit.**
- **A job set aside was really tried every time.**
- **Jobs that arrive later do not change what happens to those already waiting.**
- **"All done" means nothing waiting and nothing in hand.**
- **Clearing the line also cancels the job in hand; it does not come back.**
- **A stack of jobs is taken whole or refused whole.**

## Antidote
Queues add latency and complexity. If the consumer can keep up in real-time, a queue adds unnecessary indirection. Also, queues defer problems — a growing dead-letter queue is a symptom of a deeper issue. Don't let the queue become a graveyard of unresolved problems. Monitor dead-letter growth and address root causes.
