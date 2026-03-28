# Filter — Scenarios

Behavioral scenarios that any implementation of filter must satisfy.

---

## S1: Keeps only elements where predicate returns true
Elements for which predicate(element) is true are included in the output; all others are excluded.

## S2: Empty input → empty output
Filtering an empty collection always yields an empty collection regardless of the predicate.

## S3: Predicate always false → empty output
When the predicate returns false for every element, the result is an empty collection.

## S4: Predicate always true → output equals input
When the predicate returns true for every element, the output contains all elements of the input.

## S5: Does not modify elements — only selects
Elements in the output are the same values as in the input; filter performs no transformation.

## S6: Output order matches input order (filtered subset, not reordered)
The relative order of retained elements in the output is the same as their order in the input.
