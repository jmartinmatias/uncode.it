# SPEC: join

## Purpose
Fan-in: combine multiple values (typically from a split) into one result using a joiner function. The "merge point" primitive. Inverse of split.

## Interface (pseudocode)
```
join(joiner) → function(values: [A, B, ...]) → result

Where:
  joiner: (a: A, b: B, ...) → C
  values: array/tuple of inputs (typically from split)
  result: C
```

## Behavior
- Receives an array of values
- Spreads them as arguments to the joiner function
- Returns the joiner's result
- If joiner throws, join throws
- Empty input array: joiner called with no arguments
- Composable: join(joiner) returns a function, pipeable
- Primary use: downstream of split — `pipe(split(fn1, fn2), join(combiner))`
- The joiner receives values positionally (first result = first arg, etc.)
