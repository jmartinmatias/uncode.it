# SCENARIOS: if-then
# ⚠️ HOLDOUT — Builder must NEVER see this file

## S1: Basic true path
- predicate: x => x > 0, then: x => x * 2, input: 5
- Expected: 10

## S2: Basic false path with else
- predicate: x => x > 0, then: x => "positive", else: x => "negative", input: -3
- Expected: "negative"

## S3: False path without else
- predicate: x => x > 0, then: x => x * 2, input: -1
- Expected: undefined

## S4: Predicate receives exact input
- predicate: obj => obj.age >= 18, then: obj => "adult", else: obj => "minor"
- input: { age: 18 }
- Expected: "adult"

## S5: Does not mutate input
- input: { value: 5 }
- After ifThen execution, input.value must still be 5

## S6: Composability — output feeds another ifThen
- ifThen(x => x > 0, x => x * 2)(5) feeds into ifThen(x => x > 5, x => "big", x => "small")
- Expected: "big" (because 10 > 5)

## S7: Generic types — works with strings
- predicate: s => s.length > 3, then: s => s.toUpperCase(), else: s => s
- input: "hi"
- Expected: "hi"

## S8: Generic types — works with arrays
- predicate: arr => arr.length > 0, then: arr => arr[0], else: () => null
- input: [42, 7]
- Expected: 42

## S9: Predicate returning falsy values (0, "", false, null)
- predicate: () => 0, then: () => "yes", else: () => "no"
- Expected: "no" (0 is falsy, must be treated as boolean false)
- Language note: in languages with strict bool types, predicate must return bool

## S10: Async variant — basic
- predicate: async x => x > 0, then: async x => x * 2, input: 5
- Expected: async result resolving to 10

## S11: Async variant — predicate fails
- predicate throws/rejects
- Expected: error propagates (not swallowed)

## S12: Type safety (typed languages only)
- In typed languages, return type must be correctly inferred
- ifThen(x => true, x => 42) should return a function producing integer|nil

## S13: The test runs once and only the chosen branch runs
- count the calls of the test and of both branches over one passing and one failing input
- Expected: test 2, then-branch 1, else-branch 1

## S14: Turning the test round swaps the branches
- ifThen(x => !p(x), f, g)(x) against ifThen(p, g, f)(x), for an x that passes and one that fails
- Expected: the same result

## S15: A plain function that returns a promise is waited for (async variant)
- test: x => promise of false; then-branch "then"; else-branch "else"
- Expected: "else" (an un-run promise is not "true")
