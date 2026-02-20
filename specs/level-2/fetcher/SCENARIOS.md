# SCENARIOS: fetcher
# ⚠️ HOLDOUT

## S1: Success on first try
- const f = fetcher(async x => x * 2); (await f(5)).getOrElse(0) → 10

## S2: Fails then succeeds (retry works)
- let attempt = 0; const f = fetcher(async x => { attempt++; if (attempt < 3) throw "fail"; return x }, { retries: 3 }); (await f(42)).getOrElse(0) → 42

## S3: All retries fail — returns error
- const f = fetcher(async x => { throw "always fails" }, { retries: 2 }); (await f(1)).isError() → true

## S4: Timeout triggers retry
- const f = fetcher(async x => new Promise(r => setTimeout(() => r(x), 5000)), { timeoutMs: 100, retries: 1 }); (await f(1)).isError() → true

## S5: Fallback used after retries exhausted
- const f = fetcher(async x => { throw "fail" }, { retries: 1, fallbackFn: async x => x * 10 }); (await f(5)).getOrElse(0) → 50

## S6: onRetry called
- let retries = []; const f = fetcher(async x => { throw "fail" }, { retries: 2, onRetry: (e, n) => retries.push(n) }); await f(1); retries → [1, 2]

## S7: Never throws
- const f = fetcher(async x => { throw "boom" }, { retries: 0 }); const result = await f(1); result.isError() → true (no exception)

## S8: Exponential backoff timing
- Retry 1 after ~100ms, retry 2 after ~200ms, retry 3 after ~400ms (approximate)

## S9: Composable in pipe
- const process = pipe(x => x + 1, fetcher(async x => x * 2)); (await process(5)).getOrElse(0) → 12

## S10: Timeout resets per attempt
- let attempt = 0; const f = fetcher(async x => { attempt++; if (attempt === 1) await delay(5000); return x }, { timeoutMs: 100, retries: 1 }); (await f(42)).getOrElse(0) → 42
