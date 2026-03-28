# Mirror — Scenarios

Behavioral scenarios that any implementation of mirror must satisfy.

---

## S1: Every decision passes through mirror — none skipped within defined scope
Input/Given: A decision-making process operating within the mirror's declared scope.
Expected: Every decision made within scope produces an entry in the journal.
Must NOT: Skip decisions; allow decisions to bypass the mirror without an explicit scope exclusion.

---

## S2: Mirror records context, alternatives considered, and outcome for each decision
Input/Given: A decision with two alternatives evaluated; one selected.
Expected: The journal entry includes: the context at decision time, both alternatives, and the selected outcome.
Must NOT: Record only the outcome; omit alternatives that were considered but not chosen.

---

## S3: Decision process is unaltered — mirror does not change what is decided
Input/Given: A decision that would resolve to outcome X without the mirror attached.
Expected: The decision resolves to X with the mirror attached; only the recording differs.
Must NOT: Influence the decision; introduce latency that changes the outcome; bias toward or against any alternative.

---

## S4: Journal is append-only — no entry modified after recording
Input/Given: An entry recorded at time T; a later process attempts to modify or delete that entry.
Expected: The entry at time T is unchanged; the modification attempt is rejected or ignored.
Must NOT: Allow modification of existing journal entries; silently overwrite entries.

---

## S5: Detaching mirror restores original unobserved behavior
Input/Given: A process running with mirror attached; mirror is detached.
Expected: The process continues to function exactly as it would without the mirror; no residual mirror effects remain.
Must NOT: Leave hooks or side effects in the process after detachment; alter the process's behavior after the mirror is removed.
