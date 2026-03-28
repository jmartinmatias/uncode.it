# Observer — Scenarios

Behavioral scenarios that any implementation of observer must satisfy.

---

## S1: After observation window, high-frequency co-occurrences reported as merge candidates
Input/Given: Capabilities A and B co-occurring in 87% of observed compositions over the observation window.
Expected: A+B is reported as a merge candidate with a co-occurrence frequency of 87%.
Must NOT: Omit high-frequency co-occurrences; report them without a frequency score.

---

## S2: Low-frequency capabilities flagged as deprecation candidates
Input/Given: Capability C used only twice in 90 days across all observed ecosystems.
Expected: C is flagged as a deprecation candidate; the usage count is included in the report.
Must NOT: Silently omit low-usage capabilities; flag capabilities above the frequency threshold as deprecation candidates.

---

## S3: Observer does not alter observed systems — read-only
Input/Given: Observer running against any set of ecosystems.
Expected: No capability, routing rule, or registry entry is modified during observation.
Must NOT: Write to the registry; modify routing weights; alter any system state as a side effect of observation.

---

## S4: Insufficient data (below min sample size) → no recommendations emitted
Input/Given: Observation window completes with fewer events than min_sample_size.
Expected: The observer emits no merge or deprecation candidates; it returns a signal indicating insufficient data.
Must NOT: Emit recommendations based on insufficient data; silently return an empty list without indicating why.

---

## S5: Observation results include confidence score — recommendations below threshold not surfaced
Input/Given: A merge candidate computed with confidence 0.52; confidence threshold set at 0.75.
Expected: The merge candidate is not included in the surfaced recommendations.
Must NOT: Surface recommendations below the confidence threshold; omit the confidence score from recommendations that are surfaced.
