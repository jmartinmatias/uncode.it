# Split — Scenarios

Behavioral scenarios that any implementation of split must satisfy.

---

## S1: split divides one input into multiple outputs
A single input value is routed to multiple downstream functions, producing multiple results.

## S2: Each output branch receives the same input independently
Every branch function is called with the original input; no branch receives a transformed or consumed version.

## S3: Number of output branches is fixed at definition time
The branching factor is determined when split is constructed, not when it is called.

## S4: split does not aggregate — outputs are independent
The results of individual branches are not combined by split itself; aggregation, if needed, is a separate step.

## S5: split(f, g)(x) ≡ [f(x), g(x)] — both functions receive x
The canonical behavior is that each branch function is applied to x and results are collected in declaration order.
