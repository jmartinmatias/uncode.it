# The catalog

Every brick of uncode.it has one sheet here, with a number that never changes. The sheets and the
indexes are written by `scripts/build_catalog.py` from the specs, the Lean library, the code, the
suite and `BUGS.md`, and the suite fails when they differ from the repository. So a sheet cannot
say something the repository does not.

## Where to start

| You want to | Read |
|---|---|
| see what you can build with it today | [use-cases.md](use-cases.md) |
| call a brick from your own code | [using.md](using.md) |
| know exactly what "proved" covers | [what-proved-means.md](what-proved-means.md) |
| find something worth improving | [improving.md](improving.md), then [gaps.md](gaps.md) |
| change or add a brick | [contributing.md](contributing.md) |
| see which ideas moved between bricks, and which could | [cross-pollination.md](cross-pollination.md) |

## The indexes

| Index | Order |
|---|---|
| [index.md](index.md) | every brick by number, with its counts |
| [by-level.md](by-level.md) | by level, 0 to 10, with one line each |
| [by-family.md](by-family.md) | by the kind of job, across levels |
| [by-date.md](by-date.md) | by the day the brick was introduced |
| [lineage.md](lineage.md) | what each brick imports and what imports it |
| [gaps.md](gaps.md) | what the records show is missing |

## What a sheet holds

Each file in [bricks/](bricks/) has the same parts, in the same order:

1. **Number, level, family, day of introduction.** The number is the order of introduction.
2. **What it is.** The first paragraph of the spec's purpose.
3. **Interface.** As the spec writes it, in neutral names. Each language uses its own spelling.
4. **Built from** and **Used by.** Read from the imports of the TypeScript code, not from what a spec says it is composed of.
5. **Rules proved.** The theorems of the brick's section in the Lean library, each with the sentence that says what it means.
6. **How the code is held to the rules.** Where each language's file is, and whether a comparison with the Lean definitions runs on random cases.
7. **Faults found.** How many rows of `BUGS.md` name the brick, by class, with the row numbers.
8. **Limits and open points.** The spec's own limits, and what the changelog lists as still open.

## The two tables kept by hand

- `data/families.json`: the family of each brick.
- `data/introduced.json`: the day each brick's spec entered the repository.

A brick missing from either stops the build, so a new brick must be given a family and a day.

## Keeping it true

```bash
python3 scripts/build_catalog.py           # write the sheets and indexes
python3 scripts/build_catalog.py --check   # what the suite runs
```

The pages written by hand are `README.md`, `use-cases.md`, `using.md`, `what-proved-means.md`,
`improving.md`, `cross-pollination.md` and `contributing.md`. The generator does not touch them.
