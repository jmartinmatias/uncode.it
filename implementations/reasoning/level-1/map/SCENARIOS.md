# Map — Scenarios

Behavioral scenarios that any implementation of map must satisfy.

---

## S1: Basic transformation
Given: collection [1, 2, 3], transform fn = x * 2
Expected: [2, 4, 6]
Must NOT: modify original collection

## S2: Structure preservation
Given: collection of N items
Expected: output has exactly N items
Must NOT: map filter, deduplicate, or add items

## S3: Independence of items
Given: transform that depends on a counter incremented per call
Expected: counter increments correctly — each item is processed independently
Must NOT: result of one item's transform affect another's

## S4: Empty collection
Given: []
Expected: [] (empty output, no error)
Must NOT: throw or return null on empty input

## S5: Index availability
Given: collection [a, b, c], transform fn = (item, index) => `${index}:${item}`
Expected: ["0:a", "1:b", "2:c"]
Must NOT: index be unavailable or wrong

## S6: Concurrent map ordering
Given: async transforms that complete in reverse order (last item fastest)
Expected: output order matches input order, not completion order
Must NOT: concurrent map reorder results by completion time

## S7: Fail-fast on error
Given: transform that throws on the 2nd item of a 5-item collection
Expected: error propagates immediately; items 3–5 are not processed
Must NOT: continue processing after error in fail-fast mode
