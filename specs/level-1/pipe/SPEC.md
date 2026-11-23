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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **An empty pipe changes nothing; a pipe of one step is that step.**
- **Steps run left to right, each exactly once**, each given what the one before returned.
- **Pipes join end to end**: one long pipe is the first part, then the second.
- **When a step fails, its error comes out and no later step runs.**
- **Whatever a step returns is waited for** in the async variant before it is handed on: a plain function that returns a promise or coroutine is run to its end.
