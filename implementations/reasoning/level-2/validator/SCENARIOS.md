# Validator — Scenarios

Behavioral scenarios that any implementation of validator must satisfy.

---

## S1: Valid input → Ok(input) or true
When input satisfies all rules, the validator signals success, typically by returning Ok(input) or true.

## S2: Invalid input → Err(reason) or false with reason
When input fails a rule, the validator signals failure with an explanation of why validation failed.

## S3: Multiple rules — all must pass (AND semantics by default)
Unless otherwise configured, every rule must be satisfied for validation to succeed.

## S4: First failure — document whether validator short-circuits or collects all failures
Implementations must specify whether validation stops at the first rule failure or continues to gather all violations.

## S5: Validator does not modify input — it only evaluates it
The input is returned or reported as-is; the validator performs no coercion, normalization, or transformation.
