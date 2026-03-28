# Stream — Scenarios

Behavioral scenarios that any implementation of stream must satisfy.

---

## S1: Stream emits values over time
A stream produces a sequence of values asynchronously; values arrive as they become available.

## S2: Consumer receives each value in emission order
Values are delivered to the consumer in the same order they were emitted; ordering is preserved.

## S3: Completed stream emits no more values
After a stream signals completion, no further values are delivered to consumers.

## S4: Error in stream propagates to consumer and terminates stream
When the stream encounters an error, the error is forwarded to the consumer and the stream stops emitting.

## S5: Stream is lazy — values are not produced until consumed
Production of values begins only when a consumer subscribes or pulls; unconsumed streams do not perform work.
