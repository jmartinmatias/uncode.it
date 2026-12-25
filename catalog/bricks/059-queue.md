# 059 · queue

Level 3 (Components) · family: Flow of work · introduced 2026-03-03

## What it is

Persistent async message queue with consumers and dead-letter handling. The "work buffer" cell: decouples producers from consumers with guaranteed delivery.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2).

## Used by

[event-bus](068-event-bus.md) (level 4).

A change here reaches 9 bricks in all. Beyond the ones above, through them: [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

20 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `queue_every_message_ends_in_one_place`: Nothing is lost and nothing is handled to the end twice: every message ends up either consumed or a dead letter, and never both.
- `queue_keeps_the_order`: First in, first out: the consumed messages keep the order they came in, and so do the dead letters.
- `queue_attempts_per_message`: Every message is tried at least once and at most `maxRetries + 1` times.
- `queue_consumed_means_the_handler_succeeded`: A consumed message was consumed by its last attempt: the handler really succeeded on it.
- `queue_dead_letter_was_tried_every_time`: A dead letter was tried every time it could be, `maxRetries + 1` times, and its last attempt failed.
- `queue_first_success_is_one_attempt`: A message whose first attempt succeeds is consumed after exactly one attempt.
- `queue_nothing_fails`: When no handler ever fails, every message is consumed, in the order it came, with one attempt each.
- `queue_total_attempts_are_bounded`: The handler is never called more than `maxRetries + 1` times per message, nor fewer than once: the work done is bounded by the length of the line.
- `queue_later_pushes_change_nothing_earlier`: Messages pushed later change nothing for those already in line: working through two batches one after the other is working through them joined.
- `queue_drained_means_nothing_waiting_and_nothing_out`: Drained means nothing waiting and nothing out.
- `queue_not_drained_while_a_message_is_out`: While a message is out the queue is not drained, and pushing, batching or taking does not change that: only the end of its handling does, or a clear.
- `queue_clear_leaves_it_drained`: Clear leaves the queue drained, and takes nothing back: what was consumed and the dead letters stay as they were.
- `queue_cleared_message_never_comes_back`: A message that was out when the queue was cleared never comes back: however its handling ends afterwards, nothing is consumed, nothing becomes a dead letter and nothing is retried.
- `queue_batch_is_all_or_nothing`: A batch goes in whole or not at all: after it the line is the old line with every message of the batch at the end, or exactly the old queue.
- `queue_retried_message_keeps_its_place`: A message that failed and may be tried again goes back to the front: it is the next one taken, with one more attempt counted.
- `queue_machine_loses_nothing`: Nothing is lost when messages are pushed, cleared and handled in any order: the messages accepted are exactly those in the line, out, consumed, dead letters, or dropped by a clear.
- `queue_at_most_one_over_the_limit`: The size limit holds up to one: the line, with the message that is out, never holds more than `cap + 1` messages.
- `queue_one_over_the_limit_can_happen`: And one over does happen: with a limit of one, take the message, push another into the free place, and let the first fail.
- `queue_machine_attempts_stay_bounded`: No message is tried more often than allowed: the attempts counted on every message in the line, and on the one that is out, never exceed `retries`.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/queue` |
| Python | `implementations/python/level-3/queue` |
| Go | `implementations/go/level-3/queue` |
| Rust | `implementations/rust/level-3/src/queue.rs` |
| lunna | `implementations/lunna/level-3/queue.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/queue` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/queue_diff.py`, 400 cases.

## Faults found

16 rows in `BUGS.md`: 8 failed the spec as it stood, 8 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 175 to 182, 411, 419, 452, 468, 825 to 826, 831 to 832.

## Spec

`specs/level-3/queue/SPEC.md`, `specs/level-3/queue/SCENARIOS.md`
