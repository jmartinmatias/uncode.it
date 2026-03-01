# fetcher — Resilient Async Data Fetching

## Purpose
HTTP/data fetching with built-in retry, timeout, error handling—no try/catch needed.

## Core Operations

#### `fetcher(url, options?) → promise<result<response, error>>`
Fetch with resilience built-in.
```
fetcher('/api/users/1') → promise<result<data, fetchError>>
```

#### Options
- `retry: { attempts: 3, backoff: 'exponential' }`
- `timeout: 5000`
- `headers: { ... }`
- `body: data`

#### `retry(fn, options) → promise<result>`
Auto-retry on failure.
```
retry(fetchUser, { attempts: 3, backoff: 'exponential' })
```

#### `timeout(promise, ms) → promise<result>`
Add timeout to async operation.
```
timeout(fetch(...), 5000)
```

#### `mapResponse(result, fn) → result`
Transform response if success.
```
mapResponse(fetcher(url), validateSchema) → result<validated, error>
```

#### `fallback(result1, result2) → promise<result>`
Try first, fallback to second if error.
```
fallback(fetchAPI1, fetchAPI2)
```

## Laws

- **Timeout precedence:** timeout applies to entire retry chain
- **Backoff crescendo:** exponential grows, linear constant
- **Error type preservation:** network vs validation vs timeout

## Holdout Scenarios

1. Successful fetch
2. Network error with retry
3. Timeout
4. 4xx/5xx responses
5. Retry exhaustion
6. Fallback to secondary
7. Response validation
8. Large payload
9. Redirects
10. Auth headers
