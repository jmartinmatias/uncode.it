# Council Evaluation Report

## Summary

- **Total primitives evaluated:** 195
- **Pass:** 167 (85.6%)
- **Fail:** 28 (14.4%)
- **Overall average score:** 4.79

## Pass Rates by Language and Level

| | L0 | L1 | L2 | L3 | Total |
|---|---|---|---|---|---|
| **TypeScript** | 18/19 | 20/21 | 12/15 | 8/10 | 58/65 (89.2%) |
| **Python** | 19/19 | 17/21 | 8/15 | 8/10 | 52/65 (80.0%) |
| **Go** | 15/19 | 20/21 | 13/15 | 9/10 | 57/65 (87.7%) |

## TypeScript L0

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| identity | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| and | 5.0 | 5.0 | 4.8 | 4.7 | 4.8 | 4.86 | PASS |
| apply | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| clone | 4.7 | 4.5 | 4.6 | 4.5 | 4.8 | 4.62 | PASS |
| compare | 4.8 | 5.0 | 5.0 | 5.0 | 5.0 | 4.96 | PASS |
| compose | 4.8 | 4.8 | 5.0 | 4.5 | 4.6 | 4.74 | PASS |
| constant | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| curry | 4.5 | 4.7 | 5.0 | 4.3 | 4.5 | 4.6 | **FAIL** |
| equals | 4.8 | 4.7 | 4.8 | 4.6 | 4.8 | 4.74 | PASS |
| flip | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| is-type | 4.8 | 4.8 | 5.0 | 4.6 | 4.7 | 4.78 | PASS |
| memoize | 4.6 | 4.5 | 4.5 | 4.5 | 4.7 | 4.56 | PASS |
| noop | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| not | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| nothing | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| or | 5.0 | 5.0 | 4.8 | 4.7 | 4.8 | 4.86 | PASS |
| pair | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| partial | 4.7 | 5.0 | 5.0 | 4.5 | 4.5 | 4.74 | PASS |
| tap | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |

## TypeScript L1

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| debounce | 4.7 | 5.0 | 5.0 | 4.8 | 4.5 | 4.8 | PASS |
| defer | 4.8 | 5.0 | 5.0 | 4.8 | 4.7 | 4.86 | PASS |
| fallback | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| filter | 4.8 | 4.8 | 5.0 | 4.8 | 4.8 | 4.84 | PASS |
| guard | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| if-then | 4.7 | 5.0 | 5.0 | 4.6 | 4.7 | 4.8 | PASS |
| join | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| loop | 5.0 | 4.8 | 4.8 | 4.6 | 4.7 | 4.78 | PASS |
| map | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| memo | 4.7 | 4.6 | 4.6 | 4.6 | 4.7 | 4.64 | PASS |
| merge | 4.6 | 4.7 | 4.3 | 4.4 | 4.5 | 4.5 | **FAIL** |
| pipe | 4.8 | 5.0 | 5.0 | 4.5 | 4.5 | 4.76 | PASS |
| race | 4.8 | 5.0 | 5.0 | 4.7 | 4.7 | 4.84 | PASS |
| reduce | 4.8 | 5.0 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| retry | 5.0 | 5.0 | 4.8 | 5.0 | 4.7 | 4.9 | PASS |
| select | 5.0 | 5.0 | 5.0 | 5.0 | 4.8 | 4.96 | PASS |
| split | 5.0 | 5.0 | 5.0 | 4.6 | 4.5 | 4.82 | PASS |
| tap-l1 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| throttle | 4.8 | 5.0 | 5.0 | 4.8 | 4.5 | 4.82 | PASS |
| timeout | 4.9 | 5.0 | 5.0 | 4.8 | 4.7 | 4.88 | PASS |
| try-catch | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |

## TypeScript L2

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| batch | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| circuit-breaker | 4.5 | 5.0 | 5.0 | 4.5 | 4.5 | 4.7 | PASS |
| emitter | 4.5 | 4.5 | 5.0 | 4.5 | 5.0 | 4.7 | PASS |
| fetcher | 4.5 | 5.0 | 4.0 | 4.5 | 4.5 | 4.5 | **FAIL** |
| iterator | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| lens | 4.5 | 5.0 | 5.0 | 5.0 | 5.0 | 4.9 | PASS |
| list | 4.5 | 4.0 | 5.0 | 5.0 | 5.0 | 4.7 | **FAIL** |
| matcher | 5.0 | 4.5 | 4.5 | 5.0 | 5.0 | 4.8 | PASS |
| option | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| pool | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| result | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| scheduler | 4.5 | 5.0 | 5.0 | 4.5 | 4.5 | 4.7 | PASS |
| stream | 5.0 | 4.5 | 5.0 | 5.0 | 5.0 | 4.9 | PASS |
| transformer | 4.5 | 4.5 | 5.0 | 4.0 | 4.5 | 4.5 | **FAIL** |
| validator | 4.5 | 5.0 | 5.0 | 4.5 | 4.5 | 4.7 | PASS |

## TypeScript L3

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| api-client | 4.0 | 4.0 | 4.0 | 3.5 | 4.0 | 3.9 | **FAIL** |
| cache | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| middleware | 4.5 | 5.0 | 5.0 | 4.5 | 5.0 | 4.8 | PASS |
| monitor | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| pipeline | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| queue | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| router | 4.5 | 4.5 | 4.5 | 5.0 | 5.0 | 4.7 | PASS |
| state-machine | 4.5 | 4.0 | 4.5 | 4.0 | 4.5 | 4.3 | **FAIL** |
| store | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |
| worker | 4.5 | 4.5 | 5.0 | 4.5 | 4.5 | 4.6 | PASS |

## Python L0

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| identity | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| and | 5.0 | 5.0 | 5.0 | 4.8 | 4.8 | 4.92 | PASS |
| apply | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| clone | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| compare | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| compose | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| constant | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| curry | 4.7 | 4.8 | 5.0 | 4.7 | 4.5 | 4.74 | PASS |
| equals | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| flip | 5.0 | 5.0 | 5.0 | 4.8 | 5.0 | 4.96 | PASS |
| is_type | 4.8 | 4.5 | 5.0 | 4.5 | 4.5 | 4.66 | PASS |
| memoize | 5.0 | 5.0 | 5.0 | 4.8 | 4.8 | 4.92 | PASS |
| noop | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| not_ | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| nothing | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| or_ | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| pair | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| partial | 4.8 | 5.0 | 5.0 | 4.7 | 4.7 | 4.84 | PASS |
| tap | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |

## Python L1

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| debounce | 5.0 | 4.8 | 5.0 | 4.8 | 4.5 | 4.82 | PASS |
| defer | 4.8 | 4.8 | 4.8 | 4.5 | 4.5 | 4.68 | PASS |
| fallback | 5.0 | 5.0 | 5.0 | 4.8 | 5.0 | 4.96 | PASS |
| filter | 4.5 | 4.0 | 4.5 | 3.8 | 4.5 | 4.26 | **FAIL** |
| guard | 4.8 | 4.8 | 4.5 | 4.5 | 4.5 | 4.62 | PASS |
| if-then | 5.0 | 5.0 | 5.0 | 4.8 | 5.0 | 4.96 | PASS |
| join | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| loop | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| map | 4.5 | 4.0 | 4.5 | 3.8 | 4.5 | 4.26 | **FAIL** |
| memo | 4.8 | 4.5 | 4.5 | 4.5 | 4.5 | 4.56 | PASS |
| merge | 4.8 | 4.5 | 5.0 | 4.5 | 4.5 | 4.66 | PASS |
| pipe | 4.8 | 4.5 | 5.0 | 4.3 | 4.8 | 4.68 | **FAIL** |
| race | 4.8 | 4.8 | 5.0 | 4.8 | 4.8 | 4.84 | PASS |
| reduce | 4.8 | 4.5 | 5.0 | 4.5 | 4.7 | 4.7 | PASS |
| retry | 5.0 | 4.5 | 4.8 | 4.5 | 4.5 | 4.66 | PASS |
| select-pattern | 4.8 | 4.8 | 4.5 | 4.5 | 4.8 | 4.68 | PASS |
| split | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| tap | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| throttle | 5.0 | 4.8 | 5.0 | 4.8 | 4.5 | 4.82 | PASS |
| timeout | 4.5 | 4.5 | 4.5 | 4.0 | 4.5 | 4.4 | **FAIL** |
| try-catch | 5.0 | 5.0 | 5.0 | 4.8 | 5.0 | 4.96 | PASS |

## Python L2

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| batch | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| circuit-breaker | 5.0 | 4.8 | 4.8 | 4.5 | 4.5 | 4.72 | PASS |
| emitter | 4.8 | 4.5 | 4.0 | 4.2 | 4.5 | 4.4 | **FAIL** |
| fetcher | 4.5 | 4.0 | 4.0 | 3.8 | 4.5 | 4.16 | **FAIL** |
| iterator | 5.0 | 4.8 | 5.0 | 4.8 | 5.0 | 4.92 | PASS |
| lens | 5.0 | 4.5 | 5.0 | 4.8 | 5.0 | 4.86 | PASS |
| list | 5.0 | 4.5 | 5.0 | 4.8 | 5.0 | 4.86 | PASS |
| matcher | 4.5 | 4.5 | 4.5 | 4.0 | 4.5 | 4.4 | **FAIL** |
| option | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| pool | 4.8 | 4.5 | 4.5 | 4.3 | 4.5 | 4.52 | **FAIL** |
| result | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| scheduler | 4.5 | 4.3 | 4.5 | 4.0 | 4.0 | 4.26 | **FAIL** |
| stream | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| transformer | 4.8 | 4.5 | 5.0 | 4.3 | 4.5 | 4.62 | **FAIL** |
| validator | 4.8 | 4.8 | 5.0 | 4.3 | 4.8 | 4.74 | **FAIL** |

## Python L3

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| api-client | 4.8 | 4.0 | 4.5 | 4.3 | 4.8 | 4.48 | **FAIL** |
| cache | 5.0 | 5.0 | 5.0 | 4.8 | 5.0 | 4.96 | PASS |
| middleware | 5.0 | 4.8 | 5.0 | 4.8 | 5.0 | 4.92 | PASS |
| monitor | 4.8 | 4.5 | 4.8 | 4.5 | 4.8 | 4.68 | PASS |
| pipeline | 5.0 | 4.8 | 4.8 | 4.5 | 5.0 | 4.82 | PASS |
| queue | 4.8 | 4.3 | 5.0 | 4.5 | 4.8 | 4.68 | **FAIL** |
| router | 5.0 | 4.8 | 4.8 | 4.8 | 5.0 | 4.88 | PASS |
| state-machine | 5.0 | 4.8 | 5.0 | 4.8 | 5.0 | 4.92 | PASS |
| store | 5.0 | 4.8 | 4.8 | 4.8 | 5.0 | 4.88 | PASS |
| worker | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |

## Go L0

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| identity | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| and | 5.0 | 5.0 | 5.0 | 4.8 | 4.6 | 4.88 | PASS |
| apply | 5.0 | 5.0 | 5.0 | 4.8 | 4.8 | 4.92 | PASS |
| clone | 4.7 | 4.2 | 4.8 | 4.5 | 4.5 | 4.54 | **FAIL** |
| compare | 4.5 | 4.6 | 4.3 | 3.8 | 4.0 | 4.24 | **FAIL** |
| compose | 5.0 | 5.0 | 5.0 | 4.8 | 4.7 | 4.9 | PASS |
| constant | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| curry | 5.0 | 5.0 | 5.0 | 4.7 | 4.7 | 4.88 | PASS |
| equals | 4.8 | 4.5 | 5.0 | 4.5 | 4.5 | 4.66 | PASS |
| flip | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| is-type | 4.8 | 4.7 | 5.0 | 4.5 | 4.5 | 4.7 | PASS |
| memoize | 4.6 | 4.3 | 4.7 | 4.5 | 4.3 | 4.48 | **FAIL** |
| noop | 5.0 | 5.0 | 5.0 | 5.0 | 4.8 | 4.96 | PASS |
| not | 5.0 | 5.0 | 5.0 | 5.0 | 4.7 | 4.94 | PASS |
| nothing | 5.0 | 5.0 | 5.0 | 4.8 | 4.7 | 4.9 | PASS |
| or | 5.0 | 5.0 | 5.0 | 4.8 | 4.6 | 4.88 | PASS |
| pair | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| partial | 5.0 | 5.0 | 5.0 | 4.6 | 4.3 | 4.78 | **FAIL** |
| tap | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |

## Go L1

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| debounce | 4.7 | 4.8 | 4.8 | 4.6 | 4.5 | 4.68 | PASS |
| defer | 4.8 | 4.8 | 4.8 | 4.7 | 4.7 | 4.76 | PASS |
| fallback | 5.0 | 5.0 | 4.8 | 4.7 | 4.7 | 4.84 | PASS |
| filter | 5.0 | 4.8 | 5.0 | 5.0 | 5.0 | 4.96 | PASS |
| guard | 5.0 | 5.0 | 5.0 | 4.6 | 4.5 | 4.82 | PASS |
| if-then | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| join | 5.0 | 5.0 | 5.0 | 4.7 | 4.3 | 4.8 | **FAIL** |
| loop | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| map | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| memo | 4.8 | 4.7 | 5.0 | 4.6 | 4.7 | 4.76 | PASS |
| merge | 5.0 | 4.7 | 4.8 | 4.6 | 4.6 | 4.74 | PASS |
| pipe | 5.0 | 5.0 | 5.0 | 4.8 | 4.7 | 4.9 | PASS |
| race | 4.7 | 4.8 | 4.5 | 4.7 | 4.6 | 4.66 | PASS |
| reduce | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| retry | 5.0 | 4.8 | 4.8 | 4.7 | 4.6 | 4.78 | PASS |
| select | 5.0 | 5.0 | 5.0 | 4.7 | 4.6 | 4.86 | PASS |
| split | 5.0 | 5.0 | 5.0 | 5.0 | 4.8 | 4.96 | PASS |
| tap | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| throttle | 4.7 | 4.8 | 4.8 | 4.6 | 4.5 | 4.68 | PASS |
| timeout | 4.7 | 4.7 | 4.7 | 4.7 | 4.5 | 4.66 | PASS |
| try-catch | 5.0 | 5.0 | 5.0 | 4.8 | 4.8 | 4.92 | PASS |

## Go L2

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| batch | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| circuit-breaker | 4.8 | 4.7 | 4.8 | 4.7 | 4.6 | 4.72 | PASS |
| emitter | 4.7 | 4.6 | 4.7 | 4.5 | 4.6 | 4.62 | PASS |
| fetcher | 4.8 | 4.6 | 4.3 | 4.5 | 4.5 | 4.54 | **FAIL** |
| iterator | 5.0 | 4.8 | 5.0 | 4.7 | 4.7 | 4.84 | PASS |
| lens | 5.0 | 4.8 | 5.0 | 4.5 | 4.7 | 4.8 | PASS |
| list | 5.0 | 4.6 | 5.0 | 4.8 | 4.8 | 4.84 | PASS |
| matcher | 5.0 | 5.0 | 5.0 | 4.7 | 4.6 | 4.86 | PASS |
| option | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| pool | 4.8 | 4.8 | 4.6 | 4.8 | 4.7 | 4.74 | PASS |
| result | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | PASS |
| scheduler | 4.8 | 4.8 | 4.7 | 4.7 | 4.6 | 4.72 | PASS |
| stream | 4.2 | 4.5 | 4.8 | 3.8 | 4.0 | 4.26 | **FAIL** |
| transformer | 4.8 | 4.7 | 4.8 | 4.6 | 4.6 | 4.7 | PASS |
| validator | 5.0 | 5.0 | 5.0 | 4.8 | 4.8 | 4.92 | PASS |

## Go L3

| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |
|---|---|---|---|---|---|---|---|
| api-client | 4.8 | 4.6 | 4.5 | 4.5 | 4.7 | 4.62 | PASS |
| cache | 4.9 | 4.7 | 4.8 | 4.7 | 4.8 | 4.78 | PASS |
| middleware | 4.8 | 5.0 | 5.0 | 4.9 | 5.0 | 4.94 | PASS |
| monitor | 4.8 | 4.6 | 4.8 | 4.5 | 4.6 | 4.66 | PASS |
| pipeline | 4.8 | 4.7 | 4.7 | 4.5 | 4.7 | 4.68 | PASS |
| queue | 4.7 | 4.6 | 4.6 | 4.4 | 4.5 | 4.56 | **FAIL** |
| router | 5.0 | 4.7 | 4.7 | 4.6 | 4.8 | 4.76 | PASS |
| state-machine | 5.0 | 4.8 | 5.0 | 4.8 | 4.8 | 4.88 | PASS |
| store | 4.8 | 4.6 | 4.8 | 4.7 | 4.8 | 4.74 | PASS |
| worker | 4.7 | 4.7 | 4.7 | 4.5 | 4.7 | 4.66 | PASS |
