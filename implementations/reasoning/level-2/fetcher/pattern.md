---
reviewed: 2026-11-24
---

# Fetcher — Reasoning Pattern

## Pattern
Resilient information retrieval — going out to get what you need with built-in retry, timeout, and fallback.

## Structure
```
Given: Information you need but don't currently have, from an external source
Apply: Attempt to retrieve it with planned resilience — retries, timeouts, and fallback sources
Yield: Either the information or a clear account of why it couldn't be obtained
```

## When to Use
- When you need to acquire information from outside your current knowledge
- When the source might be unreliable, slow, or temporarily unavailable
- When there are alternative sources to fall back on
- When you need to distinguish between "couldn't find it" and "haven't tried hard enough"

## How It Works
1. Identify what you need and where to get it
2. Attempt retrieval with a timeout — don't wait forever
3. If it fails, retry with increasing patience (exponential backoff)
4. If retries are exhausted, try a fallback source
5. Return the information as Ok(data) or Err(reason) — never silently fail

## Example
You're researching a competitor's revenue for a strategy presentation.

1. **Primary source:** Check their public SEC filings. Timeout: spend 15 minutes.
2. **Retry:** If the SEC site is down, try again in 5 minutes, then 15 minutes.
3. **Fallback:** Check Crunchbase, then PitchBook, then news articles citing revenue.
4. **Final result:** Ok("$340M ARR per 2024 10-K") or Err("Revenue is private — competitor is not publicly traded, no reliable secondary sources").

Without fetcher-thinking, you either give up immediately or spend hours on a single unresponsive source.

## Failure Modes
- No timeout: spending unlimited effort on an unresponsive source
- Retrying non-transient failures: retrying a 404 (the information doesn't exist) instead of accepting the miss
- Wrong fallback order: going to lower-quality sources before exhausting higher-quality ones
- Ignoring cost: some fetches are expensive (asking a favor, burning social capital) — don't auto-retry those

## Composes With
- **Result** — Fetcher returns Result: Ok(data) or Err(reason)
- **Circuit breaker** — If a source fails repeatedly, stop trying it for a while
- **Timeout** — Every fetch attempt has a time limit
- **Cache** — Once fetched, cache the result so you don't re-fetch unnecessarily
- **Option** — The fetched value itself might be absent (source exists but has no data)

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`fetcher_*`), from the level 1 retry and timeout proofs, about a model; implementations are tested against them.
- **Try at least once, and never more often than you said you would.**
- **Stop at the first success.** Do not make "one more" attempt.
- **Report what the last attempt said**, not a summary that loses it.
- **Use the fallback only after every attempt has failed**, and tell it why.
- **Say which limit you mean: on each attempt, or on the whole effort.** They give different answers: a slow first try followed by a quick good one succeeds under the first and times out under the second.
- **Once the limit on the whole effort has passed, start nothing new.**
- **A timeout the other side reported is not your timeout.** Keep the two apart.

## Antidote
Fetcher-thinking can become an avoidance pattern: "I'll go get more information" instead of making a decision with what you have. Information retrieval has diminishing returns. At some point, you have enough to reason with, and further fetching is procrastination.
