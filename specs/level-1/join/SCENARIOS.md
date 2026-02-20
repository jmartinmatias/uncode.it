# SCENARIOS: join
# ⚠️ HOLDOUT

## S1: Combine two values
- join((a, b) => a + b)([10, 20]) → 30

## S2: Combine into object
- join((name, age) => ({ name, age }))(["JL", 40]) → { name: "JL", age: 40 }

## S3: Single value
- join(a => a * 2)([5]) → 10

## S4: Empty input
- join(() => "default")([]) → "default"

## S5: Joiner throws — join throws
- join(() => { throw "boom" })([1, 2]) → throws "boom"

## S6: Composable with split in pipe
- pipe(split(x => x * 2, x => x + 1), join((a, b) => a + b))(5) → 16 (10 + 6)

## S7: Three values
- join((a, b, c) => `${a}-${b}-${c}`)(["x", "y", "z"]) → "x-y-z"

## S8: Preserves positional order
- pipe(split(x => "first", x => "second"), join((a, b) => `${a},${b}`))(1) → "first,second"

## S9: Works with async split output
- await pipeAsync(splitAsync(async x => x * 2, async x => x + 1), join((a, b) => a + b))(5) → 16

## S10: Joiner can return any type
- join((a, b) => [a, b])([1, "hello"]) → [1, "hello"]
- join((a, b) => a > b)([5, 3]) → true
