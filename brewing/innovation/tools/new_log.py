#!/usr/bin/env python3
"""
new_log.py — Brewing Algebra log stub generator

Usage:
  python tools/new_log.py --operator fix --base-spec "ale/L5" --title "Yeast strain comparison on pale ale base"
  python tools/new_log.py --operator "substitute ∘ scale" --base-spec "ale/L5,dry-hopping/L3" --layer 1

Generates a pre-filled derivation log stub in logs/ with a unique sequential ID.
"""

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path

INNOVATION_DIR = Path(__file__).resolve().parent.parent  # brewing/innovation/
REPO_ROOT = INNOVATION_DIR.parent.parent                 # uncode.it/
LOGS_DIR = INNOVATION_DIR / "logs"
TEMPLATE_PATH = LOGS_DIR / "TEMPLATE.md"

OPERATOR_PREFIXES = {
    "substitute": "sub",
    "sub": "sub",
    "transpose": "trans",
    "trans": "trans",
    "invert": "inv",
    "inv": "inv",
    "cross": "cross",
    "scale": "scale",
    "fix": "fix",
    "free": "free",
    "stack": "stack",
    "blend": "blend",
    "partition": "part",
    "restrict": "restr",
    "reclaim": "recl",
    "sequence": "seq",
    "add": "add",
    "stage": "stage",
    "pair": "pair",
    "curate": "cur",
    "unfold": "unf",
    "iterate": "iter",
    "branch": "branch",
    "occasion": "occ",
    "limit": "lim",
    "narrate": "narr",
    "collab": "collab",
    "open": "open",
    "seed": "seed",
    "license": "lic",
    "community": "comm",
    "certify": "cert",
    "sense": "sense",
    "optimize": "opt",
    "model": "model",
    "benchmark": "bench",
    "document": "doc",
}


def get_prefix(operator: str) -> str:
    """Return the ID prefix for a given operator (or composition of operators)."""
    # Handle compositions like "substitute ∘ scale" or "fix"
    primary = re.split(r"[∘\s]+", operator.strip())[0].lower()
    return OPERATOR_PREFIXES.get(primary, primary[:4])


def get_operator_layer(operator_name: str) -> int:
    """Detect the layer of an operator by checking which subdirectory its file lives in.

    Returns 1 (Product), 2 (Encounter), 3 (Institution), or 4 (Meta).
    """
    primary = re.split(r"[∘\s]+", operator_name.strip())[0].lower()
    operators_dir = INNOVATION_DIR / "operators"

    subdirs = [
        ("encounter", 2),
        ("institution", 3),
        ("meta", 4),
    ]
    for subdir, layer in subdirs:
        candidate = operators_dir / subdir / f"{primary}.md"
        if candidate.exists():
            return layer

    # Default: Layer 1 (Product)
    return 1


def next_id(prefix: str) -> str:
    """Find the next available sequential ID for this prefix."""
    existing = []
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
    for path in LOGS_DIR.rglob("*.md"):
        if path.name == "TEMPLATE.md":
            continue
        content = path.read_text(errors="ignore")
        m = re.search(r"^id:\s*(.+)$", content, re.MULTILINE)
        if m:
            id_val = m.group(1).strip()
            match = pattern.match(id_val)
            if match:
                existing.append(int(match.group(1)))
    n = max(existing) + 1 if existing else 1
    return f"{prefix}-{n:03d}"


def generate_encounter_stub(
    operator: str,
    base_spec: str,
    layer: int,
    title: str,
    brewer: str,
    prior_log: str,
) -> str:
    log_id = next_id(get_prefix(operator))
    today = date.today().isoformat()

    return f"""---
id: {log_id}
date: {today}
brewer: {brewer}
layer: {layer}
operator: {operator}
base_spec: {base_spec}
prior_log: {prior_log}
status: hypothesis
---

# {title}

## Context

*What flight occasion is this for? What tasting context, venue, or audience shapes the sequence design?*

---

## Flight Design

| Position | Beer | Why this position |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |

---

## Ordering Principle

- [ ] Intensity arc
- [ ] Contrast arc
- [ ] Narrative arc
- [ ] Pairing arc

*Describe the specific arc logic:*

---

## Parameters

| Parameter | Value |
|---|---|
| pour_size | |
| flight_size | |
| palate_reset_position | |
| venue_type | |

---

## Execution

*What happened during the tasting? Deviations from planned sequence, audience reactions, service conditions.*

---

## Result

### Per-position sensory

| Position | Beer | Sensory notes |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |

### Arc evaluation

- [ ] The arc worked as designed
- [ ] The arc partially worked
- [ ] The arc did not work

*Did the sequence reveal differences that would be invisible in isolation?*

---

## Assessment

*Was the ordering principle confirmed? What would change in the next iteration of this flight?*
"""


def generate_institution_stub(
    operator: str,
    base_spec: str,
    layer: int,
    title: str,
    brewer: str,
    prior_log: str,
) -> str:
    log_id = next_id(get_prefix(operator))
    today = date.today().isoformat()

    return f"""---
id: {log_id}
date: {today}
brewer: {brewer}
layer: {layer}
operator: {operator}
base_spec: {base_spec}
prior_log: {prior_log}
status: hypothesis
---

# {title}

## Context

*What business or brand decision is this about? What question at the institutional level does this address?*

---

## Decision Design

| Option | Rationale | Risk |
|---|---|---|
| | | |
| | | |
| | | |

---

## Parameters

| Parameter | Value |
|---|---|
| market_channel | |
| volume_target | |
| price_point | |
| brand_positioning | |

---

## Execution

*How was this decision implemented or tested? Timeline, actors, conditions.*

---

## Result

*Did the market respond as expected? What signals (sales, feedback, channel data) confirm or contradict the hypothesis?*

---

## Assessment

*Was the decision validated? What would change in the next institutional move?*
"""


def generate_meta_stub(
    operator: str,
    base_spec: str,
    layer: int,
    title: str,
    brewer: str,
    prior_log: str,
) -> str:
    log_id = next_id(get_prefix(operator))
    today = date.today().isoformat()

    return f"""---
id: {log_id}
date: {today}
brewer: {brewer}
layer: {layer}
operator: {operator}
base_spec: {base_spec}
prior_log: {prior_log}
status: hypothesis
---

# {title}

## Context

*What about the system itself is being examined? What structural question or blind spot prompted this meta-level log?*

---

## Methodology

*How will this be measured or benchmarked? What process, tool, or comparison method is used?*

---

## Parameters

| Parameter | Value |
|---|---|
| measurement_approach | |
| baseline | |
| target_metric | |

---

## Execution

*How was the measurement carried out? Conditions, scope, any deviations from the planned methodology.*

---

## Result

*What did the measurement reveal about the system? Quantitative or structural findings.*

---

## Assessment

*Does the system need to change? What specific modification to the algebra, process, or documentation would improve outcomes?*
"""


def generate_stub(
    operator: str,
    base_spec: str,
    layer: int,
    title: str,
    brewer: str,
    prior_log: str,
) -> str:
    detected_layer = get_operator_layer(operator)

    if detected_layer == 2:
        return generate_encounter_stub(operator, base_spec, detected_layer, title, brewer, prior_log)
    elif detected_layer == 3:
        return generate_institution_stub(operator, base_spec, detected_layer, title, brewer, prior_log)
    elif detected_layer == 4:
        return generate_meta_stub(operator, base_spec, detected_layer, title, brewer, prior_log)

    # Layer 1 (Product) — existing template
    log_id = next_id(get_prefix(operator))
    today = date.today().isoformat()

    return f"""---
id: {log_id}
date: {today}
brewer: {brewer}
layer: {layer}
operator: {operator}
base_spec: {base_spec}
prior_log: {prior_log}
status: hypothesis
---

# {title}

## Observation

*What prompted this experiment? One sentence.*

## Hypothesis

**Mechanism:** *Why should this work?*

**Expected delta:** *What specific measurable or sensory change from the base recipe?*

**Failure mode:** *What result would indicate the hypothesis is wrong?*

---

## Parameters

### Base recipe
| Component | Value |
|---|---|
| Style / family | |
| OG target | |
| FG target | |
| IBU target | |
| SRM target | |
| ABV target | |
| Batch size | |

### Changes from base
| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| | | | |

### Confound controls
*What is held constant to prevent other variables affecting the result?*

---

## Brew Record

### Brew day: [YYYY-MM-DD]

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | | |
| Mash duration | | |
| Mash pH | | |
| Pre-boil volume | | |
| Pre-boil gravity | | |
| Boil duration | | |
| Post-boil volume | | |
| OG | | |
| Pitch temperature | | |
| DO at pitch (ppb) | | |
| Yeast lot | | |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| | | | |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | | |
| Package date | | |
| CO₂ volumes | | |
| DO at fill (ppb) | | |
| Volume packaged | | |

---

## Operator Notes

*Record deviations and inline observations in real time.*

---

## Result

### Measurements

| Parameter | Value |
|---|---|
| OG (measured) | |
| FG (measured) | |
| ABV (calculated) | |
| IBU | |
| SRM | |
| pH (finished beer) | |

### Sensory — at packaging (day 0)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

### Sensory — at 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

### Sensory — at 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

---

## Assessment

### Delta from base
*What specifically changed in measurable or sensory terms?*

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

*Explain:*

### Outcome label
- [ ] **Dead end**
- [ ] **Variant**
- [ ] **Significant** — brew 2 confirmation batches
- [ ] **Candidate** — open promotion process

---

## Next

*Specific parameters for the next batch, or what a future experimenter needs to know.*
"""


def main():
    parser = argparse.ArgumentParser(
        description="Generate a new Brewing Algebra derivation log stub."
    )
    parser.add_argument(
        "--operator",
        required=True,
        help='Operator name(s), e.g. "fix" or "substitute ∘ scale"',
    )
    parser.add_argument(
        "--base-spec",
        required=True,
        help='Base spec slug(s), e.g. "ale/L5" or "ale/L5,dry-hopping/L3"',
    )
    parser.add_argument(
        "--title",
        default="[Add title]",
        help="Short descriptive title for the experiment",
    )
    parser.add_argument("--layer", type=int, default=1, choices=[1, 2, 3, 4])
    parser.add_argument("--brewer", default="house")
    parser.add_argument("--prior-log", default="null")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the stub without writing to disk",
    )
    args = parser.parse_args()

    stub = generate_stub(
        operator=args.operator,
        base_spec=args.base_spec,
        layer=args.layer,
        title=args.title,
        brewer=args.brewer,
        prior_log=args.prior_log,
    )

    if args.dry_run:
        print(stub)
        return

    # Extract the generated ID from the stub
    id_match = re.search(r"^id:\s*(.+)$", stub, re.MULTILINE)
    log_id = id_match.group(1).strip() if id_match else "unknown"

    output_path = LOGS_DIR / f"{log_id}.md"
    output_path.write_text(stub)
    print(f"Created: {output_path.relative_to(REPO_ROOT)}")
    print(f"ID: {log_id}")


if __name__ == "__main__":
    main()
