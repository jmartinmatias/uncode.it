# Bug-Detector — Scenarios

Behavioral scenarios that any implementation of bug-detector must satisfy.

---

## S1: Known bug pattern in input → bug detected and reported with location
Input/Given: An artifact containing a known bug pattern (e.g., null dereference, off-by-one, SQL injection).
Expected: The detector reports at least one bug; the report includes the location (line number, node, or equivalent reference) within the artifact.
Must NOT: Report bugs without location; silently return no findings when a known pattern is present.

---

## S2: Clean input → no bugs reported
Input/Given: An artifact with no patterns matching the detector's rule set.
Expected: The detector returns an empty findings list or Ok(no_bugs).
Must NOT: Report false positives on clean input; return Err when no bugs are found.

---

## S3: Detection does not modify the analyzed artifact
Input/Given: Any artifact passed to the detector.
Expected: The artifact is identical before and after detection.
Must NOT: Mutate, annotate, or rewrite the artifact during analysis.

---

## S4: False positive rate is documented — detector may miss bugs but must not corrupt the artifact
Input/Given: An artifact with bugs that fall outside the detector's rule set.
Expected: The detector returns no findings (miss is acceptable); the artifact is not modified.
Must NOT: Corrupt or alter the artifact when it encounters an unknown pattern; claim to detect bugs it cannot detect.

---

## S5: Multiple bugs in one input → all detected (not just first)
Input/Given: An artifact containing three distinct instances of detectable bug patterns.
Expected: All three are reported in the findings list.
Must NOT: Return after the first finding; deduplicate findings that occur at different locations.
