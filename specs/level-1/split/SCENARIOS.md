# SCENARIOS: split
# ⚠️ HOLDOUT

## S1: Two functions, same input
- split(x => x * 2, x => x + 1)(5) → [10, 6]

## S2: Three functions
- split(x => x.toUpperCase(), x => x.length, x => x[0])("hello") → ["HELLO", 5, "h"]

## S3: Order matches function order
- split(x => "first", x => "second", x => "third")(1) → ["first", "second", "third"]

## S4: Single function
- split(x => x * 2)(5) → [10]

## S5: Empty split
- split()(42) → []

## S6: All receive same input (not modified between calls)
- let inputs = []; split(x => { inputs.push(x); return "a" }, x => { inputs.push(x); return "b" })("original"); inputs → ["original", "original"]

## S7: Fn throws — split throws
- split(x => x, x => { throw "boom" })(1) → throws "boom"

## S8: Async variant — concurrent
- const start = Date.now(); await splitAsync(x => delay(100).then(() => "a"), x => delay(100).then(() => "b"))(1); Date.now() - start < 150

## S9: Async variant — preserves order
- await splitAsync(x => delay(100).then(() => "slow"), x => delay(10).then(() => "fast"))(1) → ["slow", "fast"]

## S10: Composable in pipe
- pipe(x => x + 1, split(x => x * 2, x => x * 3))(5) → [12, 18]

## S11: Works with objects
- split(x => x.name, x => x.age)({ name: "JL", age: 40 }) → ["JL", 40]

## S12: When a function fails, the ones after it are not run (one after the other)
- three functions; the second fails; count the calls
- Expected: the second's failure; call counts 1, 1, 0

## S13: A plain function that throws gives a rejected promise (async variant)
- splitAsync(x => x, x => { throw "boom" })(1), handled with .catch
- Expected: the .catch receives "boom"; nothing is thrown from the call itself

## S14: A plain function that returns a promise is waited for (async variant)
- splitAsync(x => promise of x + 1, x => x * 2)(1)
- Expected: [2, 2], not an un-run promise

## S15: Two lists of functions, one after the other
- split(f, g, h)(x) against split(f, g)(x) followed by split(h)(x)
- Expected: the same list
