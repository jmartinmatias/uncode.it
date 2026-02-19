# SPEC: pipe

## Purpose
Function composition primitive. Chains functions left-to-right so the output of each becomes the input of the next. The backbone of data flow.

## Interface (pseudocode)
```
pipe(fn1, fn2, ..., fnN) → function(input) → result

Where:
  fn1: A → B
  fn2: B → C
  ...
  fnN: Y → Z
  result: pipe(fn1..fnN)(input: A) → Z
```

## Behavior
- Executes functions left-to-right (not right-to-left like compose)
- Output of fn[n] is input of fn[n+1]
- Returns a new function (curried — doesn't execute immediately)
- Empty pipe: returns identity function (input → input)
- Single function pipe: returns that function
- Must preserve type safety through the chain (in typed languages)
- Async variant: `pipeAsync` — handles promise/future-returning functions, awaiting each before passing to the next
- Error propagation: if any function throws/errors, subsequent functions do not execute
