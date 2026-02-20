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
