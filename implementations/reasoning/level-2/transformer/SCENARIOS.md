# Transformer — Scenarios

Behavioral scenarios that any implementation of transformer must satisfy.

---

## S1: transform(input) → output of target type
The transformer converts the input into a value of the expected output type.

## S2: Transformation is total — every valid input produces a valid output
For all inputs within the defined domain, the transformer returns a well-formed output without failure.

## S3: Transformer is pure — same input always produces same output
Repeated calls with the same input yield identical results; the transformer has no internal mutable state.

## S4: Transformer does not validate — invalid input behavior is documented (throw or return error)
The transformer assumes valid input; behavior on invalid input is explicitly specified rather than silently handled.

## S5: Composed transformers: transform(transform(x)) ≡ idempotent if transformer is its own inverse
When a transformer is composed with its inverse, the result equals the original input; implementations that are self-inverse must satisfy this property.
