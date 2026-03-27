# Debounce — Scenarios

Behavioral scenarios that any implementation of debounce must satisfy.

---

## S1: Only the last input in a burst is processed
When multiple inputs arrive in rapid succession, only the final one triggers the action.

## S2: Timer resets with each new input
Every new input restarts the quiet-period countdown; the action fires only after no further input arrives for the full wait duration.

## S3: Action fires after quiet period elapses
Once the timer runs to completion without interruption, the debounced action is executed.

## S4: With timeout cap — action fires at cap even if input never stops
If a maximum wait is configured, the action fires at that cap regardless of whether input continues arriving.

## S5: Intermediate inputs are permanently discarded — not queued
Inputs that arrive during the wait window are dropped, not buffered; they will not cause later executions.
