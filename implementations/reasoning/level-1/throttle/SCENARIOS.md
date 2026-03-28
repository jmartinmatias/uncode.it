# Throttle — Scenarios

Behavioral scenarios that any implementation of throttle must satisfy.

---

## S1: First input executes immediately
The very first input to arrive is processed without delay; throttle does not defer the leading edge.

## S2: Inputs during cooldown are dropped (leading edge)
Any input that arrives while the cooldown is active is silently discarded.

## S3: Cooldown expires → next input executes
After the cooldown period ends, the next incoming input is processed immediately, starting a new cooldown.

## S4: Rate never exceeds 1 per interval
At most one execution occurs per configured interval, regardless of how many inputs arrive.

## S5: Critical bypass — if implemented, critical inputs bypass throttle and execute immediately
When a critical bypass mechanism is provided, designated high-priority inputs execute without waiting for cooldown to expire; this behavior must be explicitly documented.
