---
reviewed: 2026-11-24
---

# Pool — Reasoning Pattern

## Pattern
Managing limited cognitive resources by pre-allocating, reusing, and queuing access to expensive mental capacities.

## Structure
```
Given: A limited set of expensive resources (attention, expertise, working memory slots)
Apply: Pre-allocate a fixed pool; acquire before use, release after use; queue when exhausted
Yield: Efficient utilization of scarce resources without overcommitting or creating new ones needlessly
```

## When to Use
- When you have a fixed number of things that can be active simultaneously (parallel tasks, focus areas)
- When creating new capacity is expensive and reusing existing capacity is cheap
- When demand for a resource exceeds supply and you need orderly queuing
- When resources need to be shared fairly among competing needs

## How It Works
1. Establish the pool: define how many units of the resource are available
2. Acquire: when you need the resource, check the pool — if available, take one
3. Use: apply the resource to your task
4. Release: when done, return the resource to the pool for others
5. Queue: if all resources are in use, wait your turn rather than creating a new one

## Example
You're a consultant managing five active client projects simultaneously (your pool size is 5).

- A sixth client requests work. You don't take them on immediately — the pool is full.
- You tell them: "I can start in two weeks when Project Delta wraps up" (queuing with timeout).
- Project Delta finishes. You release that slot. The queued client acquires it.
- You never exceed five simultaneous projects because quality degrades past that limit.

Another example: a team has three senior reviewers who can approve designs. A fourth design comes in — it waits in the review queue until a reviewer finishes their current review and is released back to the pool.

## Failure Modes
- Pool too small: constant queuing, everything bottlenecked, nothing gets timely attention
- Pool too large: resources spread too thin, none get adequate attention
- Forgetting to release: holding resources after you're done, causing artificial scarcity (resource leak)
- Timeout too short: giving up on the queue before a resource becomes available
- Creating outside the pool: bypassing the pool limit "just this once" until discipline collapses

## Composes With
- **Circuit breaker** — If acquired resources keep failing, stop acquiring temporarily
- **Scheduler** — Schedule when resources are acquired and released
- **Timeout** — Set a maximum wait time for resource acquisition
- **Batch** — Group requests to use a pooled resource more efficiently per acquisition

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`pool_*`) about a model; implementations are tested against them.
- **Never hold more than the agreed number.** Count a thing from the moment you start making it, not from the moment it is ready.
- **Reuse before you make.** If one lies idle, hand that one over.
- **When all are out, the asker waits in line.** Do not make an extra "just this once".
- **What comes back goes to whoever has waited longest.** It does not lie idle while someone waits.
- **A thing can be given back only once per time it was taken.**
- **Whoever stops waiting leaves the line without disturbing the others.**
- **When you shut the store, account for every item.** Each thing ever made is on the shelf, lent out, or disposed of; what comes back after closing is disposed of, not shelved and not forgotten.

## Antidote
Pool-thinking assumes the resource is truly limited and reusable. If the "resource" can actually be created cheaply on demand (it just feels expensive), you're adding unnecessary queuing overhead. Verify the constraint is real before pooling. Also, if resources degrade with reuse (unlike database connections), pooling masks the need for renewal.
