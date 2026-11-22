# Record — Scenarios

Behavioral scenarios that any use of the record pattern must satisfy.

---

## S1: Every action has the four facts
Each entry states who, what, which rule and when. An entry missing one is refused, not stored half-filled.

## S2: Time only moves forward
An entry dated before the previous one is refused. Two entries in the same second are fine.

## S3: The record comes before the action
The log holds the decision to refund before the refund is sent.

## S4: An edited record is found
Change who approved in entry 2 and the check fails at entry 2.

## S5: The receipt sums up the log
Three decisions, from 10:00 to 10:05, one fingerprint. Whoever holds the receipt can tell later whether the log was cut or changed.

## S6: The record states claims, not proof
A record saying "ana approved" shows that someone wrote that. Showing it was ana needs her signature.
