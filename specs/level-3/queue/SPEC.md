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
