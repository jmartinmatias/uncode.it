# Federation — Scenarios

Behavioral scenarios that any implementation of federation must satisfy.

---

## S1: Problem routed to specialist matching its declared capabilities
Input/Given: A problem tagged "document-analysis"; a specialist with declared capability "document-analysis" registered.
Expected: The problem is routed to that specialist.
Must NOT: Route to a specialist without the matching capability; fail when a match exists.

---

## S2: No specialist matches → "unroutable" signal, not a silent failure
Input/Given: A problem with a capability requirement for which no specialist is registered.
Expected: The federation returns Err("unroutable") or equivalent explicit signal.
Must NOT: Silently drop the problem; route to an arbitrary specialist; return Ok with no result.

---

## S3: Specialist failure → federation detects and routes to next-best match or fails explicitly
Input/Given: The best-match specialist fails while processing the problem; a second specialist with the same capability is available.
Expected: The federation routes the problem to the next-best match; if no fallback exists, returns Err("all_specialists_failed").
Must NOT: Silently discard the problem; return the failed specialist's error as a successful result.

---

## S4: New specialist added → immediately available for routing
Input/Given: A specialist registered with the federation after startup; a problem requiring its capability arrives.
Expected: The new specialist is considered for routing immediately after registration.
Must NOT: Require a restart or refresh cycle before a newly registered specialist becomes available.

---

## S5: Removed specialist → in-flight tasks complete; no new tasks routed to it
Input/Given: Specialist S is removed while processing task T; new task U arrives with matching capability.
Expected: Task T completes on S; task U is routed to a different specialist (or returns unroutable if none exists).
Must NOT: Abort task T mid-execution when S is removed; route task U to the removed specialist S.
