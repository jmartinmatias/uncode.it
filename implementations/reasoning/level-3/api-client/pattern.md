---
reviewed: 2026-03-27
---

# API Client — Reasoning Pattern

## Pattern
Structured communication with external systems — a complete protocol for asking questions outside your domain with resilience, authentication, and transformation built in.

## Structure
```
Given: A need to retrieve or send information to an external system with a defined interface
Apply: Establish a configured communication channel with auth, retry, timeout, serialization, and circuit breaking
Yield: Reliable external communication that never throws, always returns structured results, and degrades gracefully
```

## When to Use
- When you need to interact with an external source of truth repeatedly
- When communication requires authentication, serialization, and error handling
- When the external system may be unreliable and you need resilience
- When you want to add cross-cutting concerns (logging, caching) without modifying each call

## How It Works
1. Configure the client: base URL, authentication, default timeout, retry policy
2. Make requests: get, post, put, delete — all return Result, never throw
3. Auto-serialize outbound data and deserialize responses
4. Apply resilience: retry transient errors (5xx), fail fast on client errors (4xx)
5. Circuit break: if the external system fails repeatedly, stop calling it temporarily
6. Use middleware: add logging, caching, or request modification via .use()

## Example
You're a researcher who regularly queries several academic databases.

**Configure the client:**
- Base: "PubMed API"
- Auth: API key
- Timeout: 30 seconds (academic databases are slow)
- Retries: 3 with exponential backoff (servers are occasionally overloaded)
- Circuit breaker: after 5 failures, stop querying for 10 minutes

**Usage:**
- client.get("/search", { query: "CRISPR gene therapy", since: 2023 }) -> Ok({ papers: [...] }) or Err("timeout after 30s")
- client.use(loggingMiddleware) — now every request/response is logged for your research audit trail
- client.use(cachingMiddleware) — identical queries within 1 hour return cached results
- client.clone({ timeout: 60000 }) — create a variant with longer timeout for known-slow endpoints

The client handles all the messy details. Your research logic only deals with Ok(papers) or Err(reason).

## Failure Modes
- Over-configured: so much resilience that simple failures take minutes to resolve (3 retries x 30s timeout = 90s for a dead endpoint)
- Auth leakage: authentication tokens logged or exposed in error messages
- Stale circuit: circuit breaker stays open after the external system recovers (timeout too long)
- Serialization assumptions: assuming JSON when the API returns XML, or vice versa
- Middleware conflict: multiple middleware layers that interfere with each other (both try to modify headers)

## Composes With
- **Fetcher** — The underlying mechanism for making individual requests
- **Result** — All responses are Result: Ok(data) or Err(error)
- **Circuit breaker** — Wraps all calls with failure threshold protection
- **Middleware** — Extensible request/response processing chain
- **Cache** — Middleware-based caching to avoid redundant calls
- **Transformer** — Request/response body transformation

## Antidote
An API client abstracts away the external system, which can create false confidence. The abstraction may hide important nuances: rate limits, eventual consistency, partial failures in batch operations, or semantics that differ subtly from what the clean interface suggests. Occasionally look behind the abstraction — read the external system's documentation directly, understand its failure modes, and don't assume the client handles everything.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`api_*`) on a model; implementations are tested against them.
- **"No" is an answer:** a refusal (a client error) is not asked again.
- **Ask again only after a breakdown,** and never more often than allowed.
- **After enough breakdowns in a row, stop asking for a while,** even in the middle of a request; every breakdown counts toward that.

