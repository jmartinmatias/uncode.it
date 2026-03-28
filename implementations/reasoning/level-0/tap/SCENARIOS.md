# Tap — Scenarios

Behavioral scenarios that any implementation of tap must satisfy.

---

## S1: tap(fn)(x) returns x unchanged
The return value of tap is always the input value x, regardless of what fn does.

## S2: tap(fn)(x) calls fn(x) as a side effect
fn is invoked with x during execution; this is the sole purpose of tap.

## S3: fn's return value is ignored — tap always returns the input
Whatever fn returns is discarded; only x is propagated through the pipeline.

## S4: If fn throws, the error propagates (tap does not swallow errors)
tap does not wrap fn in a try/catch; exceptions from fn surface to the caller.

## S5: tap is transparent — the pipeline behaves identically with or without tap, except for side effects
Inserting tap(fn) into a pipeline does not alter the data flowing through it; only observable side effects differ.
