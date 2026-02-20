# SCENARIOS: stream
# ⚠️ HOLDOUT

## S1: Basic subscribe
- const s = stream((emit, end) => { emit(1); emit(2); emit(3); end() }); let vals = []; s.subscribe(v => vals.push(v)); await delay(10); vals → [1, 2, 3]

## S2: map
- const s = stream.of(1, 2, 3).map(x => x * 2); await s.toArray() → [2, 4, 6]

## S3: filter
- await stream.of(1, 2, 3, 4).filter(x => x % 2 === 0).toArray() → [2, 4]

## S4: reduce
- await stream.of(1, 2, 3).reduce((a, x) => a + x, 0) → 6

## S5: take
- await stream.of(1, 2, 3, 4, 5).take(3).toArray() → [1, 2, 3]

## S6: skip
- await stream.of(1, 2, 3, 4, 5).skip(2).toArray() → [3, 4, 5]

## S7: Lazy — no work before subscribe
- let started = false; const s = stream((emit, end) => { started = true; end() }); started → false; s.subscribe(() => {}); await delay(10); started → true

## S8: Unsubscribe + teardown
- let torn = false; const s = stream((emit) => { return () => torn = true }); const unsub = s.subscribe(() => {}); unsub(); torn → true

## S9: merge interleaves
- const a = stream.interval(100).take(2).map(() => "a"); const b = stream.interval(100).take(2).map(() => "b"); const result = await a.merge(b).toArray(); result.length → 4

## S10: Error propagation
- let err; const s = stream((emit, end, error) => { error("boom") }); s.subscribe(() => {}, () => {}, e => err = e); await delay(10); err → "boom"

## S11: from iterable
- await stream.from([1, 2, 3]).toArray() → [1, 2, 3]

## S12: Chained operators
- await stream.of(1, 2, 3, 4, 5).filter(x => x > 2).map(x => x * 10).take(2).toArray() → [30, 40]

## S13: tap
- let log = []; await stream.of(1, 2, 3).tap(x => log.push(x)).toArray(); log → [1, 2, 3]
