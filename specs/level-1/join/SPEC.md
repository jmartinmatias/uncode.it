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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **After a split, the joiner gets each function's result, in the order of the functions**, one value per function.
- **Joining with "give the list back" changes nothing**: split, then that join, is split. In that sense join is the other end of split.
- **A reduce is one kind of join.**
- **When the split before it fails, the joiner is never consulted.**
- **The values must be a list** (an array; in Python a list or a tuple). A string is refused: it is not a list of its characters.
- **Too few values for the joiner are refused.** TypeScript refuses when there are fewer values than the joiner's required parameters; Python refuses any mismatch, too many included. Extra values are dropped in TypeScript, as the language does with extra arguments.
- Go: `Join` hands the slice to a variadic joiner, which decides for itself; `Join2` and `Join3` are checked by the compiler.
