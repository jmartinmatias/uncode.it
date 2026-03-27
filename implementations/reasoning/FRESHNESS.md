# Pattern Freshness Tracking

Reasoning patterns are living documents — they should be reviewed whenever the corresponding code implementations change significantly.

## How to Mark a Pattern as Reviewed

Add a frontmatter block at the top of `pattern.md`:

```markdown
---
reviewed: 2026-03-27
---

# PatternName — Reasoning Pattern
...
```

The `reviewed` date is the date the pattern was last verified against the current code implementations.

## Checking Freshness

```bash
# Report all patterns missing a reviewed date
python3 scripts/check_reasoning_freshness.py --missing-only

# Report all patterns not reviewed since 2025-01-01
python3 scripts/check_reasoning_freshness.py --before 2025-01-01

# Report both
python3 scripts/check_reasoning_freshness.py --before 2025-01-01
```

## Review Triggers

A pattern should be re-reviewed when:
- A new variant is added to any language implementation (e.g., Go adds `RetryWithContext`)
- A language implementation is updated to handle an edge case the pattern doesn't mention
- A new language is added (e.g., the reasoning language itself)
- The spec changes and downstream patterns inherit the change

## Freshness SLA

Patterns at L0–L2 (stable, rarely change): review annually.
Patterns at L3–L5 (moderate change rate): review semi-annually.
Patterns at L6–L10 (actively evolving): review quarterly.
