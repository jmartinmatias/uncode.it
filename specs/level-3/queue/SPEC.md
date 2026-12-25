# SPEC: queue

## Purpose
Persistent async message queue with consumers and dead-letter handling. The "work buffer" cell: decouples producers from consumers with guaranteed delivery.

## Composed From (Level 2)
- `list`: ordered message storage
- `scheduler`: consumer management and timing
- `result`: processing outcomes
- `emitter`: queue lifecycle events
- `circuit-breaker`: consumer protection

## Interface (pseudocode)
```
queue(options?) → Queue<T>

Options:
  maxSize: number (optional: unbounded by default)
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
- FIFO ordering: first pushed, first consumed
- Consumer handler receives one message at a time
- If handler throws: message retries after retryDelayMs
  - In Python a handler that raises `CancelledError` because something it waited for was cancelled has thrown like any other
- Go's `Close` waits for a handler that runs, not for a retry. The messages not handled stay in the line, `Drain` gives `ErrClosed`, and a push is refused
- After maxRetries: message moves to dead-letter queue
- Multiple consumers: round-robin distribution
- Pause stops consumption: messages accumulate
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

### The queue as a machine (rules added 24 Nov 2026)
The rules above work through a line that is given. The faults found by reading were elsewhere: in `drain`, `clear`, the size limit and the batch. A second model covers those: a machine driven by push, batch, take, the end of a handling (ok or fail) and clear, with one message at a time out. Time is still outside it.

- **Drained means nothing waiting and nothing out.** While a message is out the queue is not drained, and pushing or taking does not change that: only the end of its handling does, or a clear.
- **Clear leaves the queue drained and takes nothing back.**
- **A message that was out when the queue was cleared never comes back:** however its handling ends, nothing is consumed, nothing becomes a dead letter, nothing is retried.
- **A batch goes in whole or not at all.**
- **A message that failed and may be tried again is the next one taken,** with one more attempt counted.
- **Nothing is lost:** the messages accepted are exactly those in the line, out, consumed, dead letters, or dropped by a clear.
- **No message is tried more often than allowed.**
- **The size limit holds up to one, and one over does happen.** The line, with the message that is out, never holds more than `maxSize + 1`. With a limit of one: take the message, push another into the free place, let the first fail, and both are in the line.

**The last rule was found by the model, not by reading, and is true of all three languages** (a test in each shows a size of 2 under a limit of 1). The limit is checked when a message is pushed, not when one comes back for its retry. Nothing was changed: counting the message that is out against the limit would refuse pushes into a line that has room. This is a decision for the owner.

### The code against the machine itself (29 Nov 2026)
The machine's rules are about `Uncode.L3.qmStep`. `scripts/queue_diff.py` runs that definition,
through Lean's interpreter (`proofs/lean/diff/QueueDiff.lean`), beside the queue in Python,
TypeScript and Go: a size limit of 1 to 4, 0 to 2 retries, no retry delay, one consumer whose every
message the test ends by hand, and up to 14 pushes, batches, oks, fails and clears. After every
event: how many are in line and which is first, the message out, what was consumed in order and
the dead letters in order (TypeScript and Go show only the length and front of their line). In the
test suite: 400 cases, about 2,900 events, all three agree. Four faults planted in the Python
queue were caught: a retried message put at the back (65 of 400 cases disagreed), one retry too
many (95), a batch that does not fit cut instead of refused (75), a message out when the queue was
cleared still counted as consumed (130).
Two things the check has to bridge, said plainly: the code takes the next message as soon as it is
free, so the model is given a `take` after every event (one of the orders its theorems cover); and
after `clear` the model drops the message out at once, while the code cannot stop a running
handler and ignores what it says when it comes back, so the test lets that handler come back right
after the clear. In Go a retry count of 0 means the default (3) and a delay of 0 means one second;
the test passes -1 and one nanosecond.

### Fixed (each was reproduced before the fix)
- **All three languages: `drain` came back too early.** It looked only at the line. A message that had been taken off the line and was still being handled, or was waiting to be tried again, did not count, so `drain` could return with work unfinished. Empty now means nothing waiting and nothing out.
- **TypeScript: an endless or very long retry delay retried after one millisecond** (the timer limit of about 24.8 days). Long waits are now waited in pieces.
- **Python: a plain function that hands back a Future was counted as consumed at once.** If the Future failed later nothing was retried. Whatever a handler hands back is now waited for.
- **Python: every consumed message was also kept for `async for`, used or not,** so memory grew with every message. A copy is kept only once someone iterates.

### Python: reading with `async for` (25 Dec 2026)
Only Python has it. Until this day the loop was always given a copy and the message stayed in the line.
Read that way, a queue with a limit was full for good after `max_size` messages, `drain` never came
back, and what was pushed before the loop began was never read.

- **Without a consumer the loop is the consumer.** A message it is given is consumed: it leaves the line, makes room under `max_size`, and `consume` and `drain` are told. The queue cannot see what the body of the loop does with it, so it is not tried again and is never a dead letter. For that, use `consume`.
- **It reads what waits in the line first,** then what is pushed. A message dropped by `clear` is not read, and `pause` holds the loop back.
- **`close` ends the loop** once it has read what is left. It does so for a paused queue too.
- **Beside a consumer the loop gets a copy,** as before. Once a loop has begun, copies are kept until they are read, so do not leave a loop for good while a consumer goes on.

### Choices made where this spec was silent
- **`clear` also drops a message that is out.** A message being handled when `clear` is called is not retried and is not a dead letter; a message waiting for its retry is dropped. Before, it came back after the clear (all three languages).
- **A batch that does not fit is refused whole** (TypeScript and Python left its first part in the queue; Go already refused it whole).
- **Go: a negative `MaxRetries` means no retries.** Zero keeps meaning "the default, 3", because Go cannot tell zero from "not set".

### Unified at the owner's word (24 Nov 2026)
- **Go: a failed message keeps its place at the front of the line, and the line waits for its retry,** as in TypeScript and Python. Before, Go put it at the back and went on with the others, so a message that failed once was consumed after the ones behind it. "Order is kept" now holds in all three languages, failures or not. No existing Go test asserted the old order; none was changed.
- **`clear` (and in Go `Close`) ends a retry wait at once in all three languages,** an endless one included.

### Still different between languages, not changed
- **TypeScript and Python refuse a push over `maxSize` with an error; Go returns `false`.**
- **Only TypeScript has `backoff: 'exponential'`.**

Rust and lunna hold the model: a line of messages in, the consumed, the dead letters and the number of attempts out.
