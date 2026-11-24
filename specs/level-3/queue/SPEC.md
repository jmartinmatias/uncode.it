# SPEC: queue

## Purpose
Persistent async message queue with consumers and dead-letter handling. The "work buffer" cell — decouples producers from consumers with guaranteed delivery.

## Composed From (Level 2)
- `list` — ordered message storage
- `scheduler` — consumer management and timing
- `result` — processing outcomes
- `emitter` — queue lifecycle events
- `circuit-breaker` — consumer protection

## Interface (pseudocode)
```
queue(options?) → Queue<T>

Options:
  maxSize: number (optional — unbounded by default)
  maxRetries: number (default 3)
  retryDelayMs: number (default 1000)

queue.push(message)              → void
queue.pushBatch(messages[])      → void
queue.consume(handler)           → unsubscribe
queue.pause()                    → void
queue.resume()                   → void
queue.size()                     → number (pending messages)
queue.deadLetter()               → T[]   (failed messages after max retries)
queue.peek()                     → T | undefined (next without consuming)
queue.clear()                    → void
queue.drain()                    → Promise<void> (wait until empty)
queue.on(event, fn)              → unsubscribe

Events: 'push', 'consume', 'retry', 'dead-letter', 'drain'
```

## Behavior
- FIFO ordering — first pushed, first consumed
- Consumer handler receives one message at a time
- If handler throws: message retries after retryDelayMs
- After maxRetries: message moves to dead-letter queue
- Multiple consumers: round-robin distribution
- Pause stops consumption — messages accumulate
- Resume restarts consumption from where it stopped
- maxSize: if reached, push blocks (backpressure) or rejects
- drain resolves when all current messages are consumed (new pushes extend it)
- Dead-letter messages are available for inspection/retry
- Queue is in-memory (not persistent across restarts)
- Thread-safe: concurrent push/consume handled correctly

## Rules proved (24 Nov 2026)
Proved in Lean about a model (`queue_*` in `proofs/lean/Uncode/Level3.lean`): the line is worked through one message at a time, in order, and handling one message is the level 1 `retry` with `maxRetries + 1` attempts. The code is tested against these rules, not proved. Time, several consumers taking turns, pause, `clear` and `maxSize` are outside the model.

- **Nothing is lost and nothing is finished twice.** Every message ends up either consumed or a dead letter, never both.
- **Order is kept.** The consumed messages are in the order they came, and so are the dead letters.
- **Every message is tried at least once and at most `maxRetries + 1` times.**
- **A consumed message was consumed by its last attempt:** the handler really succeeded on it.
- **A dead letter was tried every time it could be,** and its last attempt failed.
- **A message whose first attempt succeeds costs exactly one attempt.**
- **When no handler fails, everything is consumed in order, one attempt each.**
- **The handler is called at least once per message and at most `maxRetries + 1` times per message in all.**
- **Messages pushed later change nothing for those already in line.** Pause, resume and "new pushes extend the drain" rest on this.

### Fixed (each was reproduced before the fix)
- **All three languages: `drain` came back too early.** It looked only at the line. A message that had been taken off the line and was still being handled, or was waiting to be tried again, did not count, so `drain` could return with work unfinished. Empty now means nothing waiting and nothing out.
- **TypeScript: an endless or very long retry delay retried after one millisecond** (the timer limit of about 24.8 days). Long waits are now waited in pieces.
- **Python: a plain function that hands back a Future was counted as consumed at once.** If the Future failed later nothing was retried. Whatever a handler hands back is now waited for.
- **Python: every consumed message was also kept for `async for`, used or not,** so memory grew with every message. A copy is kept only once someone iterates.

### Choices made where this spec was silent
- **`clear` also drops a message that is out.** A message being handled when `clear` is called is not retried and is not a dead letter; a message waiting for its retry is dropped. Before, it came back after the clear (all three languages).
- **A batch that does not fit is refused whole** (TypeScript and Python left its first part in the queue; Go already refused it whole).
- **Go: a negative `MaxRetries` means no retries.** Zero keeps meaning "the default, 3", because Go cannot tell zero from "not set".

### Still different between languages, not changed
- **Go puts a failed message at the back of the line; TypeScript and Python keep it at the front.** So in Go a message that fails once is consumed after the ones behind it, and "order is kept" holds in Go only when nothing fails. This is a decision for the owner.
- **Go waits for a retry without holding up the line; TypeScript and Python hold the line** until the retry is done.
- **TypeScript and Python refuse a push over `maxSize` with an error; Go returns `false`.**
- **Python's `clear` does not cut short a retry wait that is already running;** the message is dropped when the wait ends. With an endless delay that wait never ends.
- **Only TypeScript has `backoff: 'exponential'`.**

Rust and lunna hold the model: a line of messages in, the consumed, the dead letters and the number of attempts out.
