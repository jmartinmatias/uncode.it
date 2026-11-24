# SCENARIOS: option
# ⚠️ HOLDOUT

## S1: some wraps value
- some(42).isSome() → true; some(42).isNone() → false

## S2: none is absent
- none().isSome() → false; none().isNone() → true

## S3: map on some
- some(5).map(x => x * 2) → some(10)

## S4: map on none — fn not called
- let called = false; none().map(x => { called = true; return x }); called → false

## S5: getOrElse on some
- some(42).getOrElse(0) → 42

## S6: getOrElse on none
- none().getOrElse(0) → 0

## S7: flatMap avoids nesting
- some(5).flatMap(x => x > 0 ? some(x * 2) : none()) → some(10)
- some(-1).flatMap(x => x > 0 ? some(x * 2) : none()) → none()

## S8: Falsy values are valid some
- some(0).isSome() → true; some("").isSome() → true; some(false).isSome() → true

## S9: null and undefined are values (corrected 24 Nov 2026)
- some(null).isSome() → true; some(undefined).isSome() → true
- fromNullable(null).isNone() → true; fromNullable(undefined).isNone() → true
- Until 24 Nov 2026 this scenario said some(null).isNone() → true. That contradicted SPEC.md and breaks the left identity law; see "A contradiction in this spec, settled" there.

## S10: filter
- some(5).filter(x => x > 3) → some(5)
- some(1).filter(x => x > 3) → none()
- none().filter(x => true) → none()

## S11: match
- some(42).match({ some: x => x + 1, none: () => 0 }) → 43
- none().match({ some: x => x + 1, none: () => 0 }) → 0

## S12: toResult
- some(42).toResult("missing") → ok(42)
- none().toResult("missing") → error("missing")

## S13: Chaining
- some(5).map(x => x + 1).map(x => x * 2).getOrElse(0) → 12
- none().map(x => x + 1).map(x => x * 2).getOrElse(0) → 0

## S14: none equality
- none() === none() → true (singleton)
