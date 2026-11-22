---
reviewed: 2026-11-22
---

# Signature — Reasoning Pattern

## Pattern
Before relying on "X said so", ask for something only X could have produced, tied to the exact statement, and check it against something you already know belongs to X.

## Structure
```
Given: [a statement + a claim about who made it + something only that party could produce for that statement]
Apply: [check the proof against the party's known public mark; check it covers this statement and no other]
Yield: [the statement, now attributable; or a refusal to rely on it]
```

## When to Use
- An approval, instruction or attestation arrives through a channel others can write to.
- The cost of acting on a forged statement is high: money moves, data is deleted, access is granted.
- Someone will later ask "how do you know it was them".

## Composition
- Built from level 0 `hash` (the statement is fingerprinted, then signed) and the level −1 signing contract.
- Feeds level 3 `gate`: an approval counts only when signed by a key the rule lists.

## Failure Modes
- **Checking the name, not the proof.** A message that says it is from ana is not signed by ana.
- **A proof for a different statement.** A signature on "approve request 1" reused for request 2. Bind the proof to the exact request, person and time.
- **Trusting the key because it came with the message.** The public key must be known beforehand, from a place the sender cannot write to.
- **A valid signature read as a wise decision.** It shows who decided, not that they were right.

## Antidotes
- Sign the decision, the thing decided on, the signer and the time together.
- Keep the list of public keys with the rules, under the same protection.
- Treat a stolen key as an incident: everything it signed after the theft is suspect.
