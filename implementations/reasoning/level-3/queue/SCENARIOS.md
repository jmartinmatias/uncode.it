# Queue — Scenarios

Behavioral scenarios that any implementation of queue must satisfy.

---

## S1: enqueue(x) adds x to the back
Input/Given: A queue with elements [A, B]; enqueue(C) is called.
Expected: The queue contains [A, B, C]; C is at the back.
Must NOT: Add C to the front; discard C; reorder existing elements.

---

## S2: dequeue() removes and returns front element
Input/Given: A queue with elements [A, B, C].
Expected: dequeue() returns A; the queue now contains [B, C].
Must NOT: Return B or C; leave A in the queue after dequeue; return a copy without removing.

---

## S3: dequeue() on empty queue returns None/error
Input/Given: An empty queue.
Expected: dequeue() returns None or Err("empty") — an explicit signal that the queue is empty.
Must NOT: Throw an uncaught exception; block indefinitely; return a default value without signaling emptiness.

---

## S4: FIFO order — first enqueued is first dequeued
Input/Given: Elements enqueued in order [1, 2, 3]; dequeue called three times.
Expected: Returns 1, then 2, then 3.
Must NOT: Return in LIFO order; return elements in arbitrary order.

---

## S5: size() returns current element count accurately
Input/Given: A queue with N elements after a series of enqueue and dequeue operations.
Expected: size() returns exactly N.
Must NOT: Return stale counts; return the total number of elements ever enqueued; return N+1 or N-1.
