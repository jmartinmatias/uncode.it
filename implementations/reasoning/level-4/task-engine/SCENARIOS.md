# Task-Engine — Scenarios

Behavioral scenarios that any implementation of task-engine must satisfy.

---

## S1: Task submitted → queued and eventually executed
Input/Given: A task submitted to the engine.
Expected: The task enters a queued state; it is eventually executed.
Must NOT: Drop the task silently; execute the task before it is submitted.

---

## S2: Task result retrievable after completion
Input/Given: A task that completes with result R.
Expected: The result R is retrievable via the task's ID after completion.
Must NOT: Discard the result after execution; return a different task's result.

---

## S3: Failed task → error recorded and retrievable; engine continues with other tasks
Input/Given: Task A fails; tasks B and C are also queued.
Expected: Task A's error is recorded and retrievable; B and C are executed.
Must NOT: Stop the engine on task failure; silently discard the error.

---

## S4: Task dependencies — task B with dependency on A executes only after A succeeds
Input/Given: Task B declared with dependency on task A; both submitted.
Expected: A executes first; B starts only after A completes successfully.
Must NOT: Execute B before A completes; execute B if A fails.

---

## S5: Concurrent tasks respect configured concurrency limit
Input/Given: Engine configured with concurrency limit of 2; three tasks submitted simultaneously.
Expected: At most 2 tasks are in-flight at any time; the third starts only when one of the first two completes.
Must NOT: Execute all three concurrently when the limit is 2; execute only one at a time when the limit is 2.
