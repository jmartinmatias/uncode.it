# Gate — Scenarios

Behavioral scenarios that any use of the gate pattern must satisfy.

---

## S1: A free rule lets the action through
A small refund under a rule that needs no approval is allowed at once, and recorded when done.

## S2: A guarded rule waits
A large refund is recorded as a request and nothing happens until someone else approves.

## S3: Nobody approves their own request
The requester's own approval is refused, whatever the rule says about approvers.

## S4: Only permitted approvers count
When the rule lists who may approve, an approval from anyone else is refused.

## S5: No means no
After a denial the action cannot run and cannot be approved later. A new request is needed. A denial also
takes back an approval, as long as the action has not started.

## S6: Once
An approved action is recorded as done once. Doing it again needs a new request.

## S7: The log alone is enough to audit
Given the rules and the log, a third party can replay every step and find the first one that broke a rule, including steps written around the gate.
