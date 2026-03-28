# Worker — Scenarios

Behavioral scenarios that any implementation of worker must satisfy.

---

## S1: Worker processes tasks from a queue
Input/Given: A worker connected to a queue; one or more tasks enqueued.
Expected: The worker dequeues and executes each task.
Must NOT: Ignore tasks; process tasks that were never enqueued.

---

## S2: Worker processes one task at a time (unless configured for concurrency)
Input/Given: A worker with default (single) concurrency; multiple tasks enqueued.
Expected: At any point in time, at most one task is in-flight.
Must NOT: Start task N+1 before task N completes (unless concurrency > 1 is explicitly configured).

---

## S3: Task failure is reported and worker continues with next task
Input/Given: Task A fails with an error; task B is queued after A.
Expected: Task A's failure is reported (via callback, log, or error queue); task B is subsequently processed.
Must NOT: Stop the worker on task failure; silently discard the failure without reporting it.

---

## S4: Worker can be stopped — in-progress task completes, no new tasks started
Input/Given: Worker is processing task A; stop() is called; task B is in the queue.
Expected: Task A runs to completion; task B is not started; worker enters a stopped state.
Must NOT: Abort task A mid-execution; start task B after stop() is called.

---

## S5: Worker is idle when queue is empty — does not spin or consume resources
Input/Given: A worker with an empty queue.
Expected: The worker waits without consuming CPU; it resumes when a task is enqueued.
Must NOT: Busy-loop; poll the queue at high frequency without backoff when empty.
