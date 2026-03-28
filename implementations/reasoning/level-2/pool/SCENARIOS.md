# Pool — Scenarios

Behavioral scenarios that any implementation of pool must satisfy.

---

## S1: Pool limits concurrent executions to capacity
At most `capacity` tasks run simultaneously; the pool never exceeds this concurrency limit.

## S2: Tasks beyond capacity are queued
When all slots are occupied, incoming tasks wait in a queue rather than being dropped or rejected.

## S3: Queued task executes when a slot opens
As soon as a running task completes, the next queued task is dequeued and started.

## S4: Pool size is fixed at creation
The concurrency capacity is set when the pool is constructed and does not change during its lifetime.

## S5: pool.drain() — all queued and active tasks complete before drain resolves
drain() returns a promise/future that settles only after every currently active and queued task has finished.
