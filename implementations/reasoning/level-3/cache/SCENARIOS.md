# Cache — Scenarios

Behavioral scenarios that any implementation of cache must satisfy.

---

## S1: Cache miss — fetches from source, stores result, returns it
Input/Given: A key not present in the cache; a source function that returns a value for that key.
Expected: Source is called exactly once; the returned value matches the source's return value; the value is stored so subsequent access is a hit.
Must NOT: Return undefined/null when the source returns a valid value; call the source more than once.

---

## S2: Cache hit — returns stored value without calling source
Input/Given: A key already present in the cache with a stored value.
Expected: The stored value is returned immediately; the source function is not called.
Must NOT: Call the source; return a different value than what was stored.

---

## S3: TTL expiry — after TTL, next access is a miss and re-fetches
Input/Given: A key stored with a TTL of N seconds; time advances past N seconds.
Expected: The next access for that key is treated as a miss; the source is called again; the new value is stored.
Must NOT: Return the expired value; extend TTL without an explicit refresh.

---

## S4: Invalidation — explicit invalidate(key) removes entry; next access is a miss
Input/Given: A key present in the cache; invalidate(key) is called.
Expected: The entry is removed; the next get(key) is a miss and calls the source.
Must NOT: Retain the entry after invalidation; affect other keys.

---

## S5: Cache does not modify stored values — get returns exactly what was set
Input/Given: Any value (string, number, object, array) stored via set or populated via a miss.
Expected: get(key) returns a value that is deeply equal to what was stored.
Must NOT: Serialize, clone, transform, or otherwise mutate the stored value before returning it.
