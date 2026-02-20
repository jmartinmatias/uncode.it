# SPEC: validator

## Purpose
Validate input against multiple rules, collecting all failures. Unlike guard (which fails fast on first error), validator runs ALL checks and returns a complete error report.

## Composed From (Level 0-1)
- `guard` (Level 1) — individual rule checks
- `select` (Level 1) — choose which rules apply
- `if-then` (Level 1) — conditional checks
- `map` (Level 1) — transform error messages
- `reduce` (Level 1) — accumulate errors

## Interface (pseudocode)
```
validator(rule1, rule2, ..., ruleN) → function(input) → Result<A, Error[]>

Where:
  rule: { check: A → boolean, message: string | (A → string) }
  Result: ok(input) if all pass, error([...messages]) if any fail
```

## Behavior
- Runs ALL rules against input (does not short-circuit)
- Returns ok(input) if all rules pass
- Returns error(messages[]) if any fail — includes ALL failure messages
- Rules execute in order but all run regardless of failures
- Each rule has a `check` function and a `message` (static string or function of input)
- Composable: validators can be combined — validator.and(otherValidator) merges rules
- Async variant: `validatorAsync` — for rules that need async checks (e.g., DB lookups)
- Empty validator (no rules): always returns ok
