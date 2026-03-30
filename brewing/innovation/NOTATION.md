# Operator Notation — Brewing Innovation Algebra

**Version:** 1.0 — 2026-03-29
**Applies to:** All operator expressions in derivation logs, spec files, and the NOVELTY_MAP

---

## Canonical Syntax

All operator expressions use the **named-argument function-call form**:

```
operator(param1: value, param2: source → target)
```

### Rules

1. **Operator name** — lowercase, no spaces (matches the operator file slug): `substitute`, `transpose`, `add`, `terroir`, etc.

2. **Arguments** — named, using `param: value` syntax. Use `→` to express a transformation from one value to another.

3. **Composition** — use `∘` (Unicode U+2218, "ring operator") for sequential composition:
   ```
   substitute ∘ scale(yeast: WY3787 → EC-1118, gravity: 1.072 → 1.090)
   ```

4. **Parallel branches** — use `partition(...)` as the outer operator when the same base is split:
   ```
   partition(base: duvel-std-001, arms: [terroir(malt: chateau-pilsen), terroir(malt: weyermann-barke)])
   ```

5. **Temporal trajectory** — use `timeline:` for ordered sequences of checkpoints:
   ```
   unfold(beer: duvel-std-001, timeline: [4°C → 8°C → 14°C], duration: 18 min)
   ```

6. **Nested operators** — allowed; the inner operator evaluates first:
   ```
   age(substitute(duvel-std-001, yeast: WY3787 → WY1214), medium: bourbon-oak, duration: 6 months)
   ```

---

## Short-Form (in Next sections)

In the `## Next` structured fields, use the compact form:

```
Operator: substitute(yeast: WY3787 → WY1214)
Target spec: belgian-golden-strong/L8
```

The compact form omits the base beer argument when it is obvious from context (the current log is the base).

---

## Common Patterns

### `fix` — establishing a reference
```
fix(style: belgian-golden-strong/L8, batch_id: duvel-std-001)
```

### `substitute` — ingredient swap
```
substitute(yeast: WY3787 → WY1214, rate: 0.75M/mL/°P → 0.75M/mL/°P)
```

### `transpose` — mechanism transfer
```
transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)
```

### `terroir` — provenance variation
```
terroir(ingredient: pilsner-malt, provenance: chateau-pilsen-2rs → weyermann-barke)
```

### `age` — post-fermentation maturation
```
age(beer: duvel-std-001, medium: bourbon-oak-second-fill, duration: 6 months)
```

### `dilute` — post-fermentation strength reduction
```
dilute(beer: duvel-std-001, ratio: 0.25, target: abv: 8.5% → 6.5%)
```

### `unfold` — temporal trajectory design
```
unfold(beer: duvel-std-001, timeline: [4°C@0min, 8°C@8min, 14°C@18min])
```

---

## Notation in the Hypothesis Section

In the `## Hypothesis` section of a log, the first line after the heading should state the operator expression in canonical form:

```
## Hypothesis

`terroir(ingredient: pilsner-malt, provenance: chateau-pilsen-2rs → weyermann-barke)` applied to `duvel-std-001` tests whether maltster production method (floor vs. drum malting) produces a perceptible difference in the finished beer's mid-palate character.

**Mechanism:** ...
```

The inline code block makes the operator expression parseable and visually distinct from the surrounding prose.

---

## Notation Index by File

These files use operator notation and should be checked for conformance with this spec:
- `innovation/logs/` — all log files, Hypothesis and Next sections
- `innovation/NOVELTY_MAP.md` — column headers use operator slugs (slugs only, no argument form)
- `innovation/operators/*/spec.md` — Signature blocks use formal type-annotation form (separate from this notation)

---

## Legacy Notation (to be corrected)

The following non-canonical forms appear in existing files and should be updated on next revision:

| File | Current form | Correct form |
|---|---|---|
| `duvel-novel-001.md` | `trans(ginjo-cold-fermentation, sake → belgian-strong-ale)` | `transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)` |
| `unfold-001.md` | `limit × unfold` | `restrict ∘ unfold(...)` |
