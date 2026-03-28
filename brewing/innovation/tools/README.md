# Innovation Pipeline Tools

Python scripts that make the Brewing Algebra operational. Requires Python 3.10+; no external dependencies.

## Quick Reference

```bash
# Start a new experiment
python tools/new_log.py --operator fix --base-spec "ale/L5" \
  --title "Mash temperature effect on pale ale attenuation"

# Validate all spec and operator files
python tools/validate_specs.py

# Rebuild novelty map from log records
python tools/rebuild_novelty_map.py

# Check pipeline health against SLOs
python tools/slo_check.py

# Predict fermentation completion from live readings
python tools/fermentation_model.py predict \
  --readings "0:1.068,24:1.045,48:1.028,72:1.019"

# Check if a batch is on track (alert mode)
python tools/fermentation_model.py check \
  --og 1.068 --fg-target 1.012 \
  --readings "0:1.068,24:1.045,48:1.028,72:1.019"

# Fit a model from a completed derivation log
python tools/fermentation_model.py fit --log logs/fix-001-yeast-series.md --vessel A
```

---

## Tool Reference

### `new_log.py` — Log stub generator

Generates a pre-filled derivation log with a unique sequential ID, placed in `logs/`.

```
Arguments:
  --operator      Operator name(s), e.g. "fix" or "substitute ∘ scale"  [required]
  --base-spec     Spec slug(s), e.g. "ale/L5" or "ale/L5,dry-hopping/L3"  [required]
  --title         Short descriptive title  [default: "[Add title]"]
  --layer         1–4  [default: 1]
  --brewer        Brewer name  [default: "house"]
  --prior-log     ID of prior log this builds on  [default: null]
  --dry-run       Print without writing to disk

ID assignment: sequential per operator prefix.
  fix → fix-001, fix-002, ...
  substitute → sub-001, sub-002, ...
  (see OPERATOR_PREFIXES dict in script for full mapping)
```

### `validate_specs.py` — Spec and operator file validator

Validates:
- Required frontmatter fields present
- Level assignments valid (L0–L9)
- Type matches level convention
- `uncode_analog` collision-free at the same level
- All required body sections present
- Derivation origin references resolve to actual log files

```
Arguments:
  --specs-only      Validate library specs only
  --operators-only  Validate operator files only
  --fix FILE        Validate one specific file

Exit code: 0 = valid, 1 = errors found
```

### `rebuild_novelty_map.py` — Novelty map updater

Parses all derivation logs and updates `NOVELTY_MAP.md` cells to reflect actual
explored/partial status. Run after every new log entry or status change.

```
Arguments:
  --report    Print coverage report; do not write file
  --check     Exit 1 if map would change (CI mode)

Cell status logic:
  assessed / confirmed / closed → explored(log-id)
  hypothesis / brewed           → partial
  no logs                       → open (unchanged)
```

### `fermentation_model.py` — Fermentation curve model

Fits an exponential decay model: `SG(t) = FG + (OG - FG) × exp(−k × t)`

Three subcommands:

**`fit`** — fit model from a completed derivation log
```
--log     Path to log file (relative to repo root)
--vessel  Vessel label for multi-vessel logs (e.g. "A" matches "A (US-05)")
```

**`predict`** — predict terminal gravity and timeline from live readings
```
--readings  "hour:gravity,hour:gravity,..."  e.g. "0:1.068,24:1.045,48:1.028"
```

**`check`** — alert mode for live monitoring
```
--og          Original gravity
--fg-target   Target final gravity
--readings    Current readings
--threshold   Alert threshold in SG (default: 0.004)

Exit code: 0 = on track, 2 = alert triggered
```

### `slo_check.py` — Pipeline health report

Reports on the innovation pipeline's SLO compliance:
- Active threads per quarter (target: 2–4)
- Time from log creation to brew day (target: ≤ 14 days)
- Novelty map progress (target: ≥ 4 explored cells)
- Pipeline shape (status distribution)

```
Arguments:
  --quarter  Quarter to report, e.g. "2024Q3"  [default: current quarter]
  --check    Exit 1 if any SLO breached (CI mode)
```

---

## CI Integration

Two GitHub Actions run on every pull request:

- **`validate-specs.yml`** — runs `validate_specs.py`; fails if any spec has errors
- **`validate-novelty-map.yml`** — runs `rebuild_novelty_map.py --check`; fails if the map is out of date

See `.github/workflows/` for the workflow files.
