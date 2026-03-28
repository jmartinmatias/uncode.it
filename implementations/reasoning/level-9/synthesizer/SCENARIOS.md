# Synthesizer — Scenarios

Behavioral scenarios that any implementation of synthesizer must satisfy.

---

## S1: Two domains with structural isomorphism → cross-domain insight generated
Input/Given: Domain A and domain B with demonstrated structural isomorphism (same relational structure, different surface labels).
Expected: A cross-domain insight is generated describing the shared structure and its implications.
Must NOT: Require identical surface labels to detect isomorphism; fail to generate an insight when isomorphism is confirmed.

---

## S2: Surface analogy without structural isomorphism → low-confidence label, not presented as insight
Input/Given: A metaphorical resemblance between two domains that does not hold under structural analysis.
Expected: The analogy is labeled with low confidence; it is not surfaced as a cross-domain insight.
Must NOT: Present a surface analogy as a structural insight; omit the confidence label.

---

## S3: Insight must produce at least one testable prediction → if none, confidence downgraded to decorative
Input/Given: A cross-domain insight that cannot produce any testable prediction.
Expected: The insight's confidence is downgraded to "decorative"; it is not presented as actionable.
Must NOT: Surface a decorative insight as actionable; discard the insight entirely — it may still be of interest.

---

## S4: Domain integrity check — insight must be valid within each source domain independently
Input/Given: A cross-domain insight claiming that property P holds in domain A and domain B.
Expected: P is verified as valid within domain A in isolation and valid within domain B in isolation before the insight is published.
Must NOT: Publish an insight where P is invalid in one of the source domains; skip per-domain validation.

---

## S5: Synthesis labeled with confidence tier (high/medium/low) based on isomorphism quality
Input/Given: Any completed synthesis.
Expected: The result carries one of three confidence tiers: high (strong isomorphism, testable predictions), medium (partial isomorphism), or low (weak or surface analogy).
Must NOT: Emit an unlabeled insight; assign high confidence to a surface analogy.
