# SPEC: fallback

## Purpose
Try the primary function; if it fails, try alternatives in order. Unlike retry (which repeats the same function), fallback tries different functions. The first one that succeeds wins.

## Interface (pseudocode)
```
fallback(fn1, fn2, ..., fnN) → function(input) → result

Where:
  fn1..fnN: A → B (any may throw)
  result: the return value of the first fn that doesn't throw
```

## Behavior
- Executes fn1 with input
- If fn1 succeeds, returns result immediately — fn2..fnN never execute
- If fn1 throws, tries fn2 with the SAME original input
- Continues until one succeeds or all fail
- If all fail, throws the LAST error (not the first — the last attempt is most relevant)
- Async variant: `fallbackAsync` — handles promise-returning functions
- Empty fallback (no functions): throws TypeError
- Single function fallback: equivalent to calling that function directly
- Composable: returns a plain function, pipeable
