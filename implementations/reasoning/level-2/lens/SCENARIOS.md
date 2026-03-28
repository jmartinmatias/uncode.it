# Lens — Scenarios

Behavioral scenarios that any implementation of lens must satisfy.

---

## S1: lens.get(obj) returns the focused value
get extracts the specific field or path that the lens targets from the given object.

## S2: lens.set(obj, value) returns new object with focused field set to value — original unchanged
set produces a new object with the targeted field replaced by value; the original obj is not mutated.

## S3: lens.set(obj, lens.get(obj)) ≡ obj (set-get identity)
Setting a field to its current value returns an object equal to the original; no spurious change occurs.

## S4: lens.get(lens.set(obj, v)) ≡ v (get-set identity)
Reading back a value immediately after setting it returns exactly v.

## S5: Composed lens: lens(a).compose(lens(b)).get(obj) ≡ lens(b).get(lens(a).get(obj))
Composing two lenses focuses through both fields in sequence; get traverses the path in order.
