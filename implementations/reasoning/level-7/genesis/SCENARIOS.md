# Genesis — Scenarios

Behavioral scenarios that any implementation of genesis must satisfy.

---

## S1: Domain spec with capability gaps → new capabilities spawned for each gap
Input/Given: A domain spec listing required capabilities; some of those capabilities absent from the registry.
Expected: A new capability is spawned for each gap; all gaps result in at least one spawn attempt.
Must NOT: Skip gaps silently; spawn capabilities for requirements that are already satisfied.

---

## S2: No gaps (all needed capabilities exist) → nothing spawned
Input/Given: A domain spec where every required capability is already present in the registry.
Expected: Genesis completes with no new capabilities spawned; existing capabilities are undisturbed.
Must NOT: Spawn redundant capabilities when all requirements are already covered.

---

## S3: Spawned capabilities published to registry
Input/Given: Genesis spawns capability C to fill a gap.
Expected: C is published to the registry immediately after spawning; it is discoverable via search.
Must NOT: Spawn C without publishing it; publish C under a name different from its spawned specification.

---

## S4: Spawning stops at max-spawn-per-cycle limit
Input/Given: 10 gaps identified; max_spawn_per_cycle set to 3.
Expected: Exactly 3 capabilities are spawned in this cycle; remaining 7 gaps are deferred.
Must NOT: Spawn more than max_spawn_per_cycle; lose track of deferred gaps.

---

## S5: Existing capability that covers the gap → reuse recommended instead of spawn
Input/Given: A gap for "document-analysis"; registry contains "pdf-reader" which covers the gap.
Expected: Genesis recommends reusing "pdf-reader"; no new capability is spawned for that gap.
Must NOT: Spawn a duplicate capability when an existing one already covers the gap.
