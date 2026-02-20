# SCENARIOS: result
# ⚠️ HOLDOUT

## S1: ok wraps value
- ok(42).isOk() → true; ok(42).isError() → false

## S2: error wraps reason
- error("fail").isError() → true; error("fail").isOk() → false

## S3: map on ok
- ok(5).map(x => x * 2) → ok(10)

## S4: map on error — fn not called
- let called = false; error("fail").map(x => { called = true; return x }); called → false

## S5: mapError on error
- error("fail").mapError(e => e.toUpperCase()) → error("FAIL")

## S6: mapError on ok — fn not called
- ok(5).mapError(e => "transformed") → ok(5)

## S7: flatMap
- ok(5).flatMap(x => x > 0 ? ok(x * 2) : error("negative")) → ok(10)
- ok(-1).flatMap(x => x > 0 ? ok(x * 2) : error("negative")) → error("negative")
- error("fail").flatMap(x => ok(x)) → error("fail")

## S8: getOrElse
- ok(42).getOrElse(0) → 42
- error("fail").getOrElse(0) → 0

## S9: getOrThrow
- ok(42).getOrThrow() → 42
- error("boom").getOrThrow() → throws "boom"

## S10: match
- ok(42).match({ ok: x => x + 1, error: e => 0 }) → 43
- error("fail").match({ ok: x => x + 1, error: e => -1 }) → -1

## S11: fromTryCatch
- fromTryCatch(() => JSON.parse('{"a":1}')).isOk() → true
- fromTryCatch(() => JSON.parse('{invalid}')).isError() → true

## S12: toOption
- ok(42).toOption() → some(42)
- error("fail").toOption() → none()

## S13: Chaining
- ok(5).map(x => x + 1).flatMap(x => x > 5 ? ok(x) : error("too small")).getOrElse(0) → 6
- ok(3).map(x => x + 1).flatMap(x => x > 5 ? ok(x) : error("too small")).getOrElse(0) → 0

## S14: Error can be any type
- error({ code: 404, msg: "not found" }).isError() → true
