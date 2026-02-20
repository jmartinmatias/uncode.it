# SCENARIOS: transformer
# ⚠️ HOLDOUT

## S1: Simple map
- transformer().map(x => x * 2).build()([1, 2, 3]) → [2, 4, 6]

## S2: Map then filter
- transformer().map(x => x * 2).filter(x => x > 4).build()([1, 2, 3]) → [6]

## S3: Full ETL
- transformer().filter(x => x > 0).map(x => x * 10).reduce((a, x) => a + x, 0).build()([-1, 2, 3]) → 50

## S4: Tap for logging
- let log = []; transformer().tap(x => log.push(x.length)).map(x => x * 2).build()([1, 2, 3]); log → [3]

## S5: Empty transformer is identity
- transformer().build()([1, 2, 3]) → [1, 2, 3]

## S6: Built result is a function
- typeof transformer().map(x => x).build() → "function"

## S7: Composable in pipe
- pipe(transformer().filter(x => x > 1).build(), arr => arr.length)([1, 2, 3]) → 2

## S8: Immutable builder
- const t1 = transformer().map(x => x + 1); const t2 = t1.filter(x => x > 2); t1.build()([1, 2, 3]) → [2, 3, 4]; t2.build()([1, 2, 3]) → [3, 4]

## S9: Multiple maps compose
- transformer().map(x => x + 1).map(x => x * 2).build()([1, 2]) → [4, 6]

## S10: Filter then reduce
- transformer().filter(x => x % 2 === 0).reduce((a, x) => a + x, 0).build()([1, 2, 3, 4]) → 6
