# Ingredient Lot Register

Every derivation log must reference ingredient lot IDs from this register, not ingredient names alone.
This makes experiments reproducible: the recipe + lot IDs together fully specify what was brewed.

## Directory Structure

```
inputs/
  hop-lots/
    TEMPLATE.md               ← blank lot record
    citra-2024-yakima-CIT24-003.md
    galaxy-2024-oz-GAL24-011.md
  malt-lots/
    TEMPLATE.md
    maris-otter-crisp-2024-MO24-A.md
    pilsner-weyermann-2024-PIL24-02.md
  yeast-generations/
    TEMPLATE.md
    london-ale-iii-G4-2024-08-01.md
    us05-fresh-2024-07-15.md
```

## Lot ID Convention

`[abbreviated-name]-[year]-[origin/maltster]-[sequential]`

Examples:
- `CIT24-YAK-003` — Citra, 2024, Yakima, third lot
- `MO24-CRISP-A` — Maris Otter, 2024, Crisp Malt, lot A
- `LALE3-G4-0801` — London Ale III, generation 4, pitched 2024-08-01

## Referencing a Lot in a Derivation Log

In the `Brew Record` section of the log:

```markdown
| Yeast lot  | | LALE3-G4-0801 |
```

And in the `### Changes from base` table if the lot is the variable being studied:

```markdown
| Yeast | US05-FRESH-0715 | LALE3-G4-0801 | Testing London Ale III vs US-05 |
```
