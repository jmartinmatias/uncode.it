# Signature — Scenarios

Behavioral scenarios that any use of the signature pattern must satisfy.

---

## S1: A signed statement is attributable
A statement with a signature that checks out against ana's known key is accepted as ana's.

## S2: A name is not a signature
"Approved, ana" with no signature, or with a signature that does not check out, is not relied on.

## S3: A signature covers one statement
A signature made for one request, person and time does not carry over to another request, another person or another time.

## S4: The key must already be known
A signature checked against a key that arrived with the message proves nothing.

## S5: Any change breaks it
Change one character of the statement or of the signature and the check fails.

## S6: Attribution is not correctness
A correctly signed bad decision is still a bad decision; the signature says whose it is.
