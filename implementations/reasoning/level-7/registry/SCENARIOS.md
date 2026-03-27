# Registry — Scenarios

Behavioral scenarios that any implementation of registry must satisfy.

---

## S1: publish(capability) → capability discoverable by search
Input/Given: A capability C published to the registry.
Expected: search(query matching C) returns C in the results.
Must NOT: Publish C but make it undiscoverable; return stale results that omit freshly published capabilities.

---

## S2: search(query) → returns matching capabilities ranked by relevance
Input/Given: A search query; multiple capabilities in the registry with varying degrees of match.
Expected: Matching capabilities are returned, ranked so that closer matches appear before weaker ones.
Must NOT: Return capabilities in arbitrary order; return non-matching capabilities; return an empty list when matches exist.

---

## S3: Unpublish(capability) → capability no longer discoverable
Input/Given: Capability C published and then unpublished.
Expected: search(query matching C) does not return C after unpublish.
Must NOT: Return C in search results after unpublish; require a delay before removal takes effect.

---

## S4: impact(capability) → returns all capabilities that depend on it
Input/Given: Capability A depended on by capabilities B and C; impact(A) called.
Expected: [B, C] returned (order may vary).
Must NOT: Return capabilities that do not depend on A; omit capabilities that do depend on A.

---

## S5: Registry is consistent — publish followed by search returns the published capability
Input/Given: publish(C) followed immediately by search(query matching C).
Expected: C appears in the search results.
Must NOT: Return stale results that omit C; require an explicit refresh between publish and search.
