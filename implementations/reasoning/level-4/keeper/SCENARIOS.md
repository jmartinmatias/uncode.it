# Keeper — Scenarios

Behavioral scenarios that any use of the keeper pattern must satisfy.

---

## S1: A record passed between parties stays one record
What one party wrote, another loads, checks and continues, and both end with the same fingerprint.

## S2: One writer at a time
Four parties adding at once lose no step.

## S3: Start is written before acting
Whoever looks at the record while the action is running sees it as started.

## S4: An interrupted action is not repeated
A step found started, with no outcome, is not run again. A person records what they found.

## S5: A refused step leaves no trace
A step the rules refuse changes nothing in the record.

## S6: Asking from far away
A party that cannot reach the record hands in a slip. The keeper copies it into the record once, however many times the slip arrives.

## S7: A cut record is not continued
Nobody adds to a record that fails its own check.
