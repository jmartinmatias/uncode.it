# Council — Scenarios

Behavioral scenarios that any implementation of council must satisfy.

---

## S1: Each of the 5 agents (correctness, performance, security, elegance, composability) evaluates independently
Input/Given: An artifact submitted to the council.
Expected: All five agents produce independent scores; no agent's score is derived from another's.
Must NOT: Have one agent's result influence another's before both have completed their independent evaluation.

---

## S2: All 5 scores returned — no agent's result blocks others
Input/Given: An artifact submitted to the council; one agent takes longer than others.
Expected: All five scores are included in the response; the slowest agent does not prevent the others from being returned.
Must NOT: Return a partial result if one agent is slow; block the response until all agents finish sequentially.

---

## S3: Average or weighted score computed from 5 individual scores
Input/Given: Individual scores [4.0, 3.5, 5.0, 4.2, 4.8].
Expected: The council returns an aggregate score computed from all five (e.g., average = 4.3).
Must NOT: Return only the individual scores without an aggregate; compute the aggregate from fewer than all five scores.

---

## S4: Score below threshold → FAIL verdict with specific feedback per dimension
Input/Given: A threshold of 4.0; the security agent returns a score of 3.2.
Expected: The council verdict is FAIL; the response includes specific feedback from the security agent explaining the low score.
Must NOT: Return PASS when any dimension is below threshold; return FAIL without identifying which dimension failed or why.

---

## S5: Council evaluation is deterministic given same input — same artifact produces same scores
Input/Given: The same artifact submitted to the council twice under identical conditions.
Expected: Both evaluations produce identical scores for all five dimensions.
Must NOT: Produce different scores for the same artifact without any change in input or configuration.
