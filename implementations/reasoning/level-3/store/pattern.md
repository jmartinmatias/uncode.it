---
reviewed: 2026-03-27
---

# Store — Reasoning Pattern

## Pattern
Maintaining and updating a coherent worldview — a single source of truth with change tracking, subscriptions, and undo capability.

## Structure
```
Given: A body of knowledge or state that evolves over time and has multiple consumers
Apply: Centralize it in an immutable store with controlled updates, change notifications, and history
Yield: A consistent, auditable worldview that all reasoning can rely on
```

## When to Use
- When multiple reasoning processes need to read from the same shared state
- When you need to track how your understanding has evolved (undo/redo)
- When updates should be atomic and consistent — no partial modifications
- When derived conclusions should automatically update when underlying state changes

## How It Works
1. Initialize the store with your current state of understanding
2. Read state directly or through lenses for focused access
3. Update immutably: every update creates a new state snapshot, preserving history
4. Subscribe: any process that depends on the state gets notified when it changes
5. Compute derived values: conclusions that depend on state are cached and auto-refreshed
6. Use transactions for batch updates: multiple changes, one notification

## Example
You're leading a product team. Your "store" is the shared understanding of the product:

**State:** { roadmap, userMetrics, teamCapacity, techDebt, customerFeedback }

- **get():** "What's our current product state?" — returns the full picture
- **get(userMetricsLens):** "What are our current user metrics?" — focused read
- **update(roadmapLens, addFeature("dark mode")):** Add dark mode to roadmap. Immutable: the previous roadmap is preserved in history.
- **subscribe(designer):** The designer is notified whenever the roadmap changes so they can start designs.
- **computed("launchReadiness", state => assess(state.roadmap, state.teamCapacity, state.techDebt)):** Launch readiness is automatically recalculated when any input changes.
- **transaction:** "We just finished a planning session." Update roadmap, team capacity, and tech debt assessment all at once. Subscribers get one notification, not three.
- **undo():** "That planning session was based on bad data." Revert to the previous state. All subscribers are notified of the revert.

## Failure Modes
- Stale reads: reading from a snapshot while the truth has moved on
- Update conflicts: two processes updating different parts of state simultaneously, overwriting each other
- Notification storms: every tiny change triggers cascading subscriber reactions
- History bloat: keeping every state snapshot indefinitely, consuming unbounded memory
- Computed value staleness: derived values that don't properly track their dependencies

## Composes With
- **Lens** — Targeted reads and writes into specific parts of the store
- **Emitter** — Change notifications are emitted to subscribers
- **Stream** — select() returns a stream of state changes over time
- **Option** — Safe access when a state path might not exist
- **Reducer** — Updates as pure functions: (currentState, action) -> newState

## Antidote
A central store creates a single point of truth, but also a single point of contention. When different parts of the system need to evolve at different speeds, or when some state is inherently local (it only matters to one consumer), centralizing everything creates unnecessary coupling. Not all state needs to be shared. Sometimes distributed, local state with occasional synchronization is healthier than a monolithic store.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`store_*`) on a model; implementations are tested against them.
- **You are always on a page of the notebook, and it never has more pages than you allowed:** past the limit the oldest page goes.
- **Writing a new page tears out the pages you had turned back past.**
- **Turning back and then forward again is where you were.**
- **One writer at a time,** or two changes made at once can lose one of them.
