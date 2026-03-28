---
reviewed: 2026-03-28
---

# Cooking — Domain Reasoning Layer

Cooking is the first domain application of the reasoning primitive library.
Each pattern here composes abstract primitives (pipe, map, fallback, retry, etc.)
into cooking-specific reasoning — showing how universal patterns manifest in a
concrete domain.

## The 10 Cooking Reasoning Patterns

| Pattern | Core Primitive | Reasoning Task |
|---------|---------------|----------------|
| recipe | pipe | Execute a dish as a sequential transformation pipeline |
| mise-en-place | split | Decompose a recipe into parallel independent prep tasks |
| scale | map | Multiply/divide all ingredient quantities by a factor |
| substitute | fallback | Find a replacement for a missing ingredient |
| season | retry | Iteratively taste-adjust until flavor is balanced |
| timing | join | Coordinate multiple dishes to finish together |
| flavor-profile | reduce | Extract flavor narrative from an ingredient list |
| ratio | constant | Proportion relationships that hold regardless of scale |
| technique | apply | Apply a cooking method to achieve a specific transformation |
| menu | compose | Combine recipes into a coherent meal |

## How to Use

These patterns can be invoked like any reasoning primitive:

```
<invoke pattern="season">
  dish: risotto — currently flat and one-dimensional
  target: balanced, bright, savory
</invoke>
```

Or composed in a recipe:

```
pipe(
  mise-en-place(pasta_carbonara),
  technique(render_guanciale),
  technique(cook_pasta_al_dente),
  season(egg_yolk_cheese_mixture),
  recipe(combine_off_heat_with_pasta_water),
  timing(plate_immediately)
)
```

## Why Cooking?

Cooking is an ideal domain for reasoning primitives because:
1. **Feedback loops are fast** — you taste and adjust in minutes
2. **Errors are recoverable** — most mistakes can be corrected mid-process
3. **Composition is explicit** — recipes already think in terms of sequences and combinations
4. **Everyone has intuition** — cooking examples make abstract reasoning patterns concrete

The same patterns that reason about software systems (retry a transient failure,
pipe a data transformation, join parallel processes) reason about pasta.
