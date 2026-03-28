# Store — Scenarios

Behavioral scenarios that any implementation of store must satisfy.

---

## S1: set(key, value) stores value
Input/Given: set("foo", 42) called on a store.
Expected: The value 42 is associated with key "foo" in the store.
Must NOT: Silently discard the value; store it under a different key.

---

## S2: get(key) returns stored value
Input/Given: "foo" has been set to 42.
Expected: get("foo") returns 42.
Must NOT: Return a different value; return None/undefined for a key that exists.

---

## S3: get(key) for missing key returns None/undefined, not an error
Input/Given: Key "bar" has never been set.
Expected: get("bar") returns None or undefined — an explicit absence signal.
Must NOT: Throw an exception; return a default value without documenting that behavior; return null when the contract says undefined, or vice versa without documentation.

---

## S4: delete(key) removes entry; subsequent get returns None
Input/Given: "foo" is set to 42; delete("foo") is called.
Expected: get("foo") returns None after deletion.
Must NOT: Retain the value after delete; affect other keys.

---

## S5: Store is isolated — changes to one store do not affect another
Input/Given: Two store instances A and B; A.set("x", 1).
Expected: B.get("x") returns None.
Must NOT: Share state between store instances; leak writes from one instance to another.
