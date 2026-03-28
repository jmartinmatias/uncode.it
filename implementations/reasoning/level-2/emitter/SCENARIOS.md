# Emitter — Scenarios

Behavioral scenarios that any implementation of emitter must satisfy.

---

## S1: emit(event, payload) delivers payload to all registered listeners for event
When emit is called, every listener registered for that event name receives the payload.

## S2: No listeners → emit is a no-op (no error)
Emitting an event with no registered listeners completes silently without throwing.

## S3: on(event, fn) registers fn; fn called on every subsequent emit of event
After registration, fn is invoked for each future emit of that event until explicitly removed.

## S4: off(event, fn) removes fn; fn not called after removal
After deregistration, fn will not be invoked even if the event is emitted again.

## S5: Listeners for different events do not interfere
Emitting event A does not trigger listeners registered for event B; event namespaces are independent.
