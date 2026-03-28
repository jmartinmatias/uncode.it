# Option — Scenarios

Behavioral scenarios that any implementation of option must satisfy.

---

## S1: Some(v).map(f) ≡ Some(f(v))
Mapping over a present value applies f and wraps the result in Some.

## S2: None.map(f) ≡ None — map on None does nothing
Mapping over the absent case returns None without invoking f.

## S3: Some(v).getOrElse(d) ≡ v
Extracting from a present value yields v; the default d is ignored.

## S4: None.getOrElse(d) ≡ d
Extracting from the absent case yields the default value d.

## S5: Some(v).flatMap(f) ≡ f(v) where f returns Option
flatMap on a present value applies f directly and returns the resulting Option without double-wrapping.

## S6: None.flatMap(f) ≡ None — flatMap on None does nothing
flatMap on the absent case returns None without calling f.
