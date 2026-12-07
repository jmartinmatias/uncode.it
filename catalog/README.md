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
| read where the same arrangement could work outside software, and what it gives a build with nobody watching | [../reports/analysis/checking-by-rule.pdf](../reports/analysis/checking-by-rule.pdf) |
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

## Built on the library it describes

The generator uses the Python bricks, loaded from the checkout as [using.md](using.md) says.

| Brick | What it does here | What that buys |
|---|---|---|
| [chain](bricks/091-chain.md), and [hash](bricks/090-hash.md) under it | `data/register.json` is a chain with one entry per brick: number, level, name, day. A brick is added at the end when it is first catalogued. | A number, once given, cannot change or be given again. Swap two entries, edit one, or delete the file, and the build stops and says which entry. A new brick with an early day gets the next number, not an old one. |
| [validator](bricks/053-validator.md), with [result](bricks/049-result.md) | Checks the shape of the two tables kept by hand, and of every entry of the register. | A brick named in two families, or a day not written as a date, is reported by name. Before, the second family silently won. |
| [registry](bricks/079-registry.md) | Every brick is published into one, with what it imports. "Used by" is its `dependents`. | The first use of a level 7 brick outside its tests. It found that the registry could not hold levels 8 to 10. |

The last seal of the register is printed at the top of [index.md](index.md). It guards against a
renumbering by mistake. It does not guard against someone who rewrites the register and the index
together; for that the seal would have to be kept outside the repository, as the chain's own sheet says.

**What using it found.** Trying the register's check on damaged files showed that Python's
`chain.verify` raised an error on a file holding nothing, where TypeScript answers false. It is
row 661 of `BUGS.md`, fixed the same day.

**The registry (level 7), tried and then adopted for one job.** `examples/catalog-on-registry/`
put the catalog's data into it. It refused the 9 bricks of levels 8 to 10 (row 662 of `BUGS.md`,
fixed). Since then the generator publishes every brick into a registry and takes "Used by" from
it; the line "A change here reaches" on 23 sheets is new with it. The example's README lists
seven more points that are not fixed, on its search and on what an entry can hold.

**What is not used, and why.** pipe, map, filter and reduce were tried for the lists and tables.
Python's own comprehensions say the same in less, and the bricks added nothing a rule could
check. record was not used for the register: a record is a decision (who, what, under which rule,
when), and a catalogue entry is not one. The sheets themselves are not sealed: they change with
every fault row, and git already keeps their history.

## Keeping it true

```bash
python3 scripts/build_catalog.py           # write the sheets and indexes
python3 scripts/build_catalog.py --check   # what the suite runs
```

The pages written by hand are `README.md`, `use-cases.md`, `using.md`, `what-proved-means.md`,
`improving.md`, `cross-pollination.md` and `contributing.md`. The generator does not touch them.
