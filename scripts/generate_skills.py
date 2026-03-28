#!/usr/bin/env python3
"""
generate_skills.py — Builds the complete skill + agent specification system
for the 84 reasoning patterns.

Outputs:
  implementations/reasoning/skills/{level}/{id}.yaml
  implementations/reasoning/skills/{level}/{id}.agent.json
  implementations/reasoning/skills/index.yaml
  implementations/reasoning/bundles/foundation.md
  implementations/reasoning/bundles/core.md
  implementations/reasoning/bundles/systems.md
  implementations/reasoning/bundles/autonomous.md
  implementations/reasoning/ORCHESTRATOR.md
  implementations/reasoning/skills/README.md
"""

import os
import re
import json
import yaml
import textwrap
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
REPO = Path(__file__).parent.parent
REASONING = REPO / "implementations" / "reasoning"
SKILLS_DIR = REASONING / "skills"
BUNDLES_DIR = REASONING / "bundles"

# ---------------------------------------------------------------------------
# Level → class mapping
# ---------------------------------------------------------------------------
LEVEL_CLASS = {
    "level-neg3": "math",
    "level-0": "primitive",
    "level-1": "transform",
    "level-2": "type",
    "level-3": "system",
    "level-4": "system",
    "level-5": "system",
    "level-6": "autonomous",
    "level-7": "autonomous",
    "level-8": "autonomous",
    "level-9": "meta",
    "level-10": "meta",
}

LEVEL_INT = {
    "level-neg3": -3,
    "level-0": 0,
    "level-1": 1,
    "level-2": 2,
    "level-3": 3,
    "level-4": 4,
    "level-5": 5,
    "level-6": 6,
    "level-7": 7,
    "level-8": 8,
    "level-9": 9,
    "level-10": 10,
}

# Patterns ordered for iteration (sorted by level int)
LEVEL_ORDER = [
    "level-neg3", "level-0", "level-1", "level-2", "level-3",
    "level-4", "level-5", "level-6", "level-7", "level-8",
    "level-9", "level-10",
]

# Spawn-capable patterns
SPAWN_PATTERNS = {"factory", "genesis", "council", "federation"}

# Loop classification
def get_loop(level_int: int):
    if level_int <= 5:
        return None
    if 6 <= level_int <= 8:
        return "convergence"
    return "open"


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def extract_pattern_section(text: str) -> str:
    """Extract the first prose line from ## Pattern section."""
    m = re.search(r'## Pattern\s*\n+(.*?)(?:\n\n|\n##)', text, re.DOTALL)
    if m:
        # take first non-empty line
        for line in m.group(1).strip().splitlines():
            line = line.strip()
            if line:
                return line
    return ""


def extract_structure(text: str):
    """Extract G/A/Y from the ## Structure code block.
    Returns dict with keys 'given', 'apply', 'yield'.
    Also handles 'Core Operations' sections for level-neg3."""
    # Try standard Structure code block
    m = re.search(r'## Structure\s*\n```[^\n]*\n(.*?)```', text, re.DOTALL)
    if m:
        block = m.group(1)
        result = {}
        for key, label in [('given', 'Given'), ('apply', 'Apply'), ('yield', 'Yield')]:
            km = re.search(rf'{label}:\s*\[?(.*?)\]?\s*$', block, re.MULTILINE | re.IGNORECASE)
            if km:
                result[key] = km.group(1).strip().rstrip(']').strip()
        if result:
            return result
    # Fallback: try Core Operations section as a description
    m2 = re.search(r'## Core Operations\s*\n(.*?)(?:\n##|\Z)', text, re.DOTALL)
    if m2:
        ops_block = m2.group(1).strip()
        # Build a compact single-line summary from bullet points
        bullets = re.findall(r'\*\*([^*]+)\*\*:\s*([^\n]+)', ops_block)
        ops_str = "; ".join(f"{k}: {v.strip().rstrip('.')}" for k, v in bullets[:3])
        return {
            'given': 'domain elements + classification criteria',
            'apply': ops_str if ops_str else 'apply core operations',
            'yield': 'derived relationships and classifications',
        }
    return {}


def extract_composes_with(text: str) -> list:
    """Extract bolded pattern names from ## Composes With bullets."""
    m = re.search(r'## Composes With\s*\n(.*?)(?:\n##|\Z)', text, re.DOTALL)
    if not m:
        return []
    block = m.group(1)
    # Match "- **name**" or "- **name**:" patterns
    names = re.findall(r'-\s+\*\*([^*]+)\*\*', block)
    # Normalize: lowercase, strip
    result = []
    for name in names:
        name = name.strip().lower().rstrip(':')
        if name:
            result.append(name)
    return result


def extract_antidote(text: str) -> str:
    """Extract the first bolded pattern name from ## Antidote section."""
    m = re.search(r'## Antidote\s*\n(.*?)(?:\n##|\Z)', text, re.DOTALL)
    if not m:
        return ""
    block = m.group(1)
    nm = re.search(r'\*\*([^*]+)\*\*', block)
    if nm:
        return nm.group(1).strip().lower()
    return ""


def load_pattern(pattern_dir: Path) -> dict | None:
    """Load and parse a pattern.md file."""
    md_path = pattern_dir / "pattern.md"
    if not md_path.exists():
        return None
    text = md_path.read_text(encoding="utf-8")

    # Determine level from path
    level_name = pattern_dir.parent.name  # e.g. "level-1"
    level_int = LEVEL_INT.get(level_name, 0)
    pattern_id = pattern_dir.name  # e.g. "map"

    summary = extract_pattern_section(text)
    structure = extract_structure(text)
    composes = extract_composes_with(text)
    antidote = extract_antidote(text)

    # Derive up/down from composes_with
    # "up" = patterns that feed into this one (higher abstraction, used before)
    # We can't fully determine direction from composes_with alone, so we
    # include all composes_with as "down" (downstream) and leave "up" for
    # patterns that reference this one. For the spec, we use the spec's
    # example which shows up as patterns to compose before and down as after.
    # Since we don't have directional info, we'll use the full list for both
    # up and down in a simplified form, noting that the index can be queried.
    # The spec example for map shows: up=[split,filter], down=[reduce,filter,pipe,result]
    # We'll just use composes_with for "down" and leave "up" as empty for now.
    # Actually, let's include composes_with as just the neighbors list.
    # We'll call it "composes" in the output and split to up/down heuristically.

    return {
        "id": pattern_id,
        "level_name": level_name,
        "level_int": level_int,
        "class": LEVEL_CLASS.get(level_name, "system"),
        "summary": summary,
        "given": structure.get("given", ""),
        "apply": structure.get("apply", ""),
        "yield": structure.get("yield", ""),
        "composes_with": composes,
        "antidote": antidote,
        "has_loop": level_int >= 6,
        "has_spawn": pattern_id in SPAWN_PATTERNS,
    }


# ---------------------------------------------------------------------------
# Collect all patterns
# ---------------------------------------------------------------------------

def collect_all_patterns() -> list:
    patterns = []
    for level_name in LEVEL_ORDER:
        level_dir = REASONING / level_name
        if not level_dir.exists():
            continue
        for pattern_dir in sorted(level_dir.iterdir()):
            if not pattern_dir.is_dir():
                continue
            p = load_pattern(pattern_dir)
            if p:
                patterns.append(p)
    return patterns


# ---------------------------------------------------------------------------
# Token estimator (rough: 1 token ≈ 4 chars)
# ---------------------------------------------------------------------------

def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


# ---------------------------------------------------------------------------
# YAML skill spec writer
# ---------------------------------------------------------------------------

def build_skill_yaml(p: dict) -> str:
    """Build the ~100 token .yaml skill spec."""
    # Compress G/A/Y to fit
    G = p["given"][:120] if p["given"] else ""
    A = p["apply"][:120] if p["apply"] else ""
    Y = p["yield"][:80] if p["yield"] else ""

    # Composes: use all composes_with as "down", antidote separate
    down = p["composes_with"][:6]  # cap at 6
    antidote = p["antidote"] or ""

    lines = [
        f'id: {p["id"]}',
        f'L: {p["level_int"]}',
        f'class: {p["class"]}',
        f'summary: "{p["summary"]}"',
    ]
    if G:
        lines.append(f'G: "{G}"')
    if A:
        lines.append(f'A: "{A}"')
    if Y:
        lines.append(f'Y: "{Y}"')
    if down:
        lines.append(f'composes: {json.dumps(down)}')
    if antidote:
        lines.append(f'antidote: {antidote}')

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# JSON agent manifest writer
# ---------------------------------------------------------------------------

def build_agent_json(p: dict) -> str:
    """Build the ~80 token .agent.json manifest."""
    loop = get_loop(p["level_int"])

    # Compact G and Y for the manifest
    G_compact = p["given"][:80] if p["given"] else ""
    Y_compact = p["yield"][:60] if p["yield"] else ""

    obj = {
        "id": p["id"],
        "L": p["level_int"],
        "class": p["class"],
        "loop": loop,
        "G": G_compact,
        "Y": Y_compact,
        "composes": p["composes_with"][:6],
        "spawn": p["has_spawn"],
        "cancel": True,
    }
    return json.dumps(obj, separators=(",", ":")) + "\n"


# ---------------------------------------------------------------------------
# Write all skill files
# ---------------------------------------------------------------------------

def write_skill_files(patterns: list) -> dict:
    """Write .yaml and .agent.json for each pattern. Returns token stats."""
    stats = {}
    for p in patterns:
        level_dir = SKILLS_DIR / p["level_name"]
        level_dir.mkdir(parents=True, exist_ok=True)

        yaml_content = build_skill_yaml(p)
        yaml_path = level_dir / f'{p["id"]}.yaml'
        yaml_path.write_text(yaml_content, encoding="utf-8")

        json_content = build_agent_json(p)
        json_path = level_dir / f'{p["id"]}.agent.json'
        json_path.write_text(json_content, encoding="utf-8")

        stats[p["id"]] = {
            "yaml_tokens": estimate_tokens(yaml_content),
            "json_tokens": estimate_tokens(json_content),
        }
    return stats


# ---------------------------------------------------------------------------
# Index YAML
# ---------------------------------------------------------------------------

def write_index_yaml(patterns: list):
    lines = [
        "# Reasoning Primitive Index — 84 patterns",
        "# Load this to select patterns, then load individual .yaml for detail.",
        "# Format: id | level | class | summary (1 line each)",
        "primitives:",
    ]
    for p in patterns:
        summary_short = p["summary"][:90]
        lines.append(
            f'  - {{id: {p["id"]}, L: {p["level_int"]}, class: {p["class"]}, s: "{summary_short}"}}'
        )
    content = "\n".join(lines) + "\n"
    index_path = SKILLS_DIR / "index.yaml"
    index_path.write_text(content, encoding="utf-8")
    print(f"  index.yaml: ~{estimate_tokens(content)} tokens")
    return content


# ---------------------------------------------------------------------------
# Bundle builder
# ---------------------------------------------------------------------------

def build_bundle_entry(p: dict) -> str:
    """Build a single ~60 token bundle entry for a pattern."""
    invoke_params = p["given"][:100] if p["given"] else "..."
    contract = ""
    if p["apply"] and p["yield"]:
        contract = f'{p["apply"][:80].rstrip(".")} → {p["yield"][:60]}'
    elif p["apply"]:
        contract = p["apply"][:100]
    elif p["yield"]:
        contract = p["yield"][:100]

    composes_str = ""
    if p["composes_with"]:
        composes_str = ", ".join(p["composes_with"][:4])

    antidote_str = f'. **Antidote:** {p["antidote"]}' if p["antidote"] else ""

    entry = f"""## REASONING PRIMITIVE: {p["id"]} [L{p["level_int"]}, {p["class"]}]
**Invoke:** `{p["id"]}({invoke_params})`
**Contract:** {contract}.
**Composes:** {composes_str}{antidote_str}.
---
"""
    return entry


BUNDLE_DEFS = [
    {
        "name": "foundation",
        "filename": "foundation.md",
        "levels": ["level-neg3", "level-0"],
        "title": "Reasoning Bundle: Foundation",
        "use_when": "Mathematical foundations + pure primitives. No I/O, no side effects.",
        "description": "Mathematical foundations + pure primitives. No I/O, no side effects.",
    },
    {
        "name": "core",
        "filename": "core.md",
        "levels": ["level-0", "level-1", "level-2"],
        "title": "Reasoning Bundle: Core",
        "use_when": "Working toolkit for decisions, transforms, error handling.",
        "description": "Working toolkit for decisions, transforms, error handling.",
    },
    {
        "name": "systems",
        "filename": "systems.md",
        "levels": ["level-3", "level-4", "level-5"],
        "title": "Reasoning Bundle: Systems",
        "use_when": "System patterns with I/O, state, and infrastructure.",
        "description": "System patterns with I/O, state, and infrastructure.",
    },
    {
        "name": "autonomous",
        "filename": "autonomous.md",
        "levels": ["level-6", "level-7", "level-8", "level-9", "level-10"],
        "title": "Reasoning Bundle: Autonomous",
        "use_when": "Self-modifying and meta-reasoning patterns with safety bounds.",
        "description": "Self-modifying and meta-reasoning patterns with safety bounds.",
    },
]


def write_bundles(patterns: list):
    BUNDLES_DIR.mkdir(parents=True, exist_ok=True)
    for bundle in BUNDLE_DEFS:
        level_set = set(bundle["levels"])
        bundle_patterns = [p for p in patterns if p["level_name"] in level_set]
        # Deduplicate (level-0 appears in both foundation and core)
        seen = set()
        deduped = []
        for p in bundle_patterns:
            if p["id"] not in seen:
                seen.add(p["id"])
                deduped.append(p)

        count = len(deduped)
        entries = [build_bundle_entry(p) for p in deduped]
        body = "\n".join(entries)
        token_est = estimate_tokens(body) + 50

        header = f"""# {bundle["title"]}
**Patterns:** {count} | **Token cost:** ~{token_est} | **Use when:** {bundle["use_when"]}
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
---

"""
        content = header + body
        out_path = BUNDLES_DIR / bundle["filename"]
        out_path.write_text(content, encoding="utf-8")
        print(f"  bundles/{bundle['filename']}: {count} patterns, ~{estimate_tokens(content)} tokens")


# ---------------------------------------------------------------------------
# ORCHESTRATOR.md
# ---------------------------------------------------------------------------

ORCHESTRATOR_CONTENT = """\
# Reasoning Primitives — Orchestrator Protocol

This document defines how to select, invoke, chain, and manage the 84 reasoning
patterns in any LLM environment: Claude Code, Claude API, offline/internal models,
or a multi-agent orchestrator.

---

## 1. Pattern Selection

**Step 1 — Load the index** (~500 tokens). The index lists all 84 patterns with
level, class, and a one-line summary. Use it to identify candidate patterns.

```
load: implementations/reasoning/skills/index.yaml
```

**Step 2 — Load individual specs** (~100 tokens each). Once you know which
patterns to use, load their `.yaml` files for full G/A/Y contracts.

```
load: implementations/reasoning/skills/level-1/map.yaml
load: implementations/reasoning/skills/level-2/result.yaml
```

**Step 3 — Load a bundle** (optional, ~1000-2500 tokens). For tasks where you
don't yet know which patterns you'll need, load the matching bundle as a system
prompt injection. See Section 6.

**Class guide:**
- `math` (L-3): foundations — set theory, boolean algebra, lambda calculus, category theory
- `primitive` (L0): pure functions — identity, compose, filter, map, reduce, etc.
- `transform` (L1): collection transforms — map, filter, reduce, pipe, split, join
- `type` (L2): type-safe containers — result, option, list, stream, validator
- `system` (L3-L5): stateful system patterns — cache, queue, circuit-breaker, agent
- `autonomous` (L6-L8): self-modifying patterns — factory, council, evolver, federation
- `meta` (L9-L10): meta-reasoning — philosopher, synthesizer, transcender, empathy, mirror

---

## 2. Invocation Syntax

Standard XML-tag invocation. Works across all LLM families without special tooling.

```xml
<invoke pattern="map" session="abc123">
  collection: [item1, item2, item3]
  fn: extract key points
  concurrent: true
</invoke>
```

**Fields:**
- `pattern` — pattern id from index (required)
- `session` — unique session id for chaining and budget tracking (required)
- All other fields — pattern-specific parameters from the `G:` (Given) contract

**Minimal invocation:**
```xml
<invoke pattern="filter" session="s001">
  collection: [a, b, c, d]
  predicate: starts with vowel
</invoke>
```

---

## 3. Response Envelope

```xml
<result pattern="map" session="abc123" status="ok" tokens_used="234">
  [key_points_1, key_points_2, key_points_3]
</result>
```

**On failure:**
```xml
<result pattern="map" session="abc123" status="err" tokens_used="89">
  Err(transformation_failed: item 2 had no extractable key points)
</result>
```

**Fields:**
- `status` — `ok` or `err`
- `tokens_used` — actual tokens consumed by this invocation
- Body — `Ok(value)` or `Err(reason)` following the pattern's `Y:` (Yield) contract

---

## 4. Chaining

Pipe the `Ok` body from one result into the next invocation's parameters.

```xml
<!-- Step 1: split -->
<invoke pattern="split" session="s002">
  input: "user feedback: slow, confusing UI, crashes on save"
  delimiter: comma
</invoke>

<result pattern="split" session="s002" status="ok" tokens_used="45">
  ["slow", "confusing UI", "crashes on save"]
</result>

<!-- Step 2: map (uses output of split) -->
<invoke pattern="map" session="s002">
  collection: ["slow", "confusing UI", "crashes on save"]
  fn: classify as performance | ux | stability
  concurrent: true
</invoke>

<result pattern="map" session="s002" status="ok" tokens_used="110">
  Ok([performance, ux, stability])
</result>

<!-- Step 3: reduce -->
<invoke pattern="reduce" session="s002">
  collection: [performance, ux, stability]
  fn: count by category
  init: {}
</invoke>
```

**Short-circuit on Err:** If any step returns `Err`, skip downstream steps that
depend on its output. Log the error and apply the antidote pattern (see Section 7).

---

## 5. Budget Management

Token budget per invocation, by level tier:

| Tier | Levels | Budget |
|------|--------|--------|
| Primitive | L-3 to L2 | 200 tokens |
| System | L3 to L5 | 400 tokens |
| Autonomous | L6 to L8 | 800 tokens |
| Meta | L9 to L10 | 1200 tokens |

**Enforcement rules:**
1. Before invoking, check remaining session budget.
2. If the pattern's tier budget > remaining budget, return `Err(budget_exceeded)`.
3. Track cumulative `tokens_used` across all invocations in the session.
4. For autonomous/meta patterns with loops, charge budget per iteration.

**Recommended session budgets:**
- Simple task (1-3 patterns): 600 tokens
- Standard task (4-10 patterns): 2000 tokens
- Complex pipeline (10+ patterns): 5000 tokens
- Autonomous agent loop: 10000 tokens

---

## 6. Bundle Loading Strategy

**Tiered loading — always start with the index:**

```
Tier 0 (always): load index.yaml             ~500 tokens
Tier 1 (when needed): load matching bundle   ~1000-2500 tokens
Tier 2 (on demand): load individual .yaml    ~100 tokens each
```

**Bundle selection by task type:**

| Task type | Bundle to load |
|-----------|----------------|
| Math proof, logic, classification | `bundles/foundation.md` |
| Data processing, decisions, transforms | `bundles/core.md` |
| API calls, state management, queues | `bundles/systems.md` |
| Self-improving reasoning, agent loops | `bundles/autonomous.md` |

**System prompt injection (offline/Claude/API):**
```
[SYSTEM]
You are equipped with reasoning primitives. The following bundle defines your
available patterns and their invocation contracts:

<bundle>
{paste contents of bundles/core.md here}
</bundle>

Use <invoke> syntax to invoke patterns. Always return results in <result> envelopes.
```

---

## 7. Error Handling

When a pattern returns `Err`, choose one of three strategies:

**Strategy A — Apply antidote:**
Each pattern's `.yaml` has an `antidote:` field. Load the antidote pattern's spec
and invoke it on the failed input.

```yaml
# From map.yaml: antidote: reduce
# map returned Err(transformation_failed: item 2 had no key points)
# → invoke reduce with fail_tolerant=true to collect partial results
```

**Strategy B — Escalate to fallback:**
If the antidote also returns `Err`, escalate: invoke `result` pattern to wrap and
propagate the error with context, then let the caller decide.

```xml
<invoke pattern="result" session="s003">
  status: err
  reason: map_failed_item2 + reduce_fallback_failed
  context: original_input
</invoke>
```

**Strategy C — Propagate:**
For pipeline steps where a single Err should abort the whole chain, propagate
the Err up and halt the session. Log `session_id`, `pattern`, `tokens_used`,
and `Err(reason)` for debugging.

**Decision rule:**
- Err in a primitive (L0-L2) → try antidote first
- Err in a system pattern (L3-L5) → escalate with context
- Err in autonomous/meta (L6-L10) → propagate + log + halt loop

---

## 8. Offline / Internal Model Guidance

When API access is unavailable or you are using an internal model:

**Option A — Embed bundle in system prompt:**
1. Choose the appropriate bundle file (`foundation.md`, `core.md`, etc.)
2. Paste the full bundle content into the system prompt between `<bundle>` tags
3. Use `<invoke>` syntax in user messages
4. The model treats the bundle as its reasoning toolkit

**Option B — Embed index + on-demand specs:**
1. Paste `index.yaml` into the system prompt (~500 tokens)
2. When a pattern is needed, append the relevant `.yaml` spec to the context
3. This minimizes upfront token cost while keeping patterns accessible

**Option C — Embed foundation + core for general use:**
For a general-purpose reasoning assistant with no task-specific profile:
```
system_prompt = foundation.md + core.md  # ~3500 tokens, covers 55 patterns
```

**Invocation in offline mode:**
The `<invoke>/<result>` XML syntax is self-documenting — models understand it
from the bundle headers alone. No special API or tool registration needed.

---

## 9. Agent Loop Protocol (L6-L10)

Autonomous patterns (L6-L8: factory, council, evolver, federation, genesis,
registry, discoverer, governor, observer) and meta patterns (L9-L10: philosopher,
synthesizer, transcender, empathy, mirror, narrative) may run in loops.

### Loop types:
- `convergence` (L6-L8): loop terminates when quality threshold is met or max iterations reached
- `open` (L9-L10): loop terminates only on explicit halt signal or hard iteration cap

### Convergence detection:
```xml
<invoke pattern="factory" session="loop-001" iteration="3">
  spec: reasoning capability for X
  threshold: 0.8
  candidate: attempt_3_description
</invoke>

<result pattern="factory" session="loop-001" status="ok" tokens_used="412"
        score="0.85" converged="true" iterations="3">
  Ok(validated_capability)
</result>
```

**Convergence fields in result envelope:**
- `score` — current quality score (0.0-1.0)
- `converged` — true when score ≥ threshold
- `iterations` — number of loop iterations completed

### Safety bounds (mandatory for all autonomous patterns):

| Parameter | Default | Hard cap |
|-----------|---------|----------|
| max_iterations | 10 | 50 |
| token_budget_per_iter | tier budget | 3× tier budget |
| convergence_threshold | 0.7 | 1.0 |
| halt_on_divergence | true | — |

**Divergence detection:** If score decreases for 3 consecutive iterations,
halt the loop and return the best result seen so far with `status="diverged"`.

**Spawn control:** Only `factory`, `genesis`, `council`, and `federation` may
spawn sub-agents. Spawned agents inherit a fraction of the parent's remaining
budget (default: 40% per child, capped at 3 children). Set `spawn: false` in
the manifest to disable spawning.

### Meta pattern loop handling (L9-L10):

Open loops (`philosopher`, `synthesizer`, `transcender`, `empathy`, `mirror`,
`narrative`) do not have convergence criteria. Apply these limits:

1. **Question budget:** Max 15 output items per invocation
2. **Simulation depth:** Trace consequences to max 3 dependency levels
3. **Hard iteration cap:** 20 iterations per session, regardless of progress
4. **Actionability filter:** Tag each output as `load-bearing | interesting | decorative`

---

## Quick Reference

```
Pattern selection:   load index.yaml → pick by class/level → load .yaml for detail
Bundle injection:    <bundle>{bundle_content}</bundle> in system prompt
Invoke:              <invoke pattern="X" session="Y"> params </invoke>
Result:              <result pattern="X" session="Y" status="ok|err"> value </result>
Chain:               Ok(value) from result → next invoke's params
Budget:              L0-L2: 200t | L3-L5: 400t | L6-L8: 800t | L9-L10: 1200t
Error:               antidote → escalate → propagate
Loop safety:         max_iterations=10, halt_on_divergence=true
```
"""


def write_orchestrator():
    out_path = REASONING / "ORCHESTRATOR.md"
    out_path.write_text(ORCHESTRATOR_CONTENT, encoding="utf-8")
    print(f"  ORCHESTRATOR.md: ~{estimate_tokens(ORCHESTRATOR_CONTENT)} tokens")


# ---------------------------------------------------------------------------
# README.md for skills/
# ---------------------------------------------------------------------------

README_CONTENT = """\
# Reasoning Primitives — Skill & Agent Specification System

84 reasoning patterns, each available as a compact skill spec (`.yaml`) and agent
manifest (`.agent.json`). Load them individually or as pre-bundled prompt injections.

---

## File Formats

### `.yaml` — Skill spec (~100 tokens each)

```yaml
id: map
L: 1
class: transform
summary: "Apply the same transformation to every item in a collection..."
G: "a collection of items + a transformation"
A: "the transformation to each item independently"
Y: "a new collection of the same size and structure, with every element transformed"
composes: ["filter", "reduce", "pipe", "compose"]
antidote: reduce
```

**Fields:**
- `id` — pattern name (matches directory name)
- `L` — level integer (-3 to 10)
- `class` — math | primitive | transform | type | system | autonomous | meta
- `summary` — one-line description of what the pattern does
- `G` — Given: the inputs/preconditions
- `A` — Apply: the transformation/operation
- `Y` — Yield: the output contract
- `composes` — patterns this one commonly chains with
- `antidote` — pattern to use when this one is misapplied or fails

### `.agent.json` — Agent manifest (~80 tokens each)

```json
{
  "id": "map",
  "L": 1,
  "class": "transform",
  "loop": null,
  "G": "a collection of items + a transformation",
  "Y": "a new collection of the same size and structure",
  "composes": ["filter", "reduce", "pipe", "compose"],
  "spawn": false,
  "cancel": true
}
```

**Fields:**
- `loop` — null (L≤5) | "convergence" (L6-8) | "open" (L9-10)
- `spawn` — true only for factory, genesis, council, federation
- `cancel` — always true (all patterns support cancellation)

---

## Directory Structure

```
skills/
  index.yaml              # 84-pattern index, ~500 tokens
  README.md               # this file
  level-neg3/             # math foundations (4 patterns)
    set-theory.yaml
    set-theory.agent.json
    boolean-algebra.yaml
    ...
  level-0/                # pure primitives (19 patterns)
  level-1/                # transforms (21 patterns)
  level-2/                # types (15 patterns)
  level-3/ .. level-5/    # system patterns (20 patterns)
  level-6/ .. level-8/    # autonomous patterns (9 patterns)
  level-9/ .. level-10/   # meta patterns (6 patterns)
```

---

## Loading a Bundle into Any LLM

Bundles are pre-built prompt-injectable Markdown files in `../bundles/`:

| Bundle | Levels | Patterns | Token cost | Use when |
|--------|--------|----------|------------|----------|
| `foundation.md` | -3, 0 | ~23 | ~1500t | Math proofs, logic, classification |
| `core.md` | 0, 1, 2 | ~55 | ~3500t | Transforms, decisions, error handling |
| `systems.md` | 3, 4, 5 | ~20 | ~1300t | I/O, state, infrastructure |
| `autonomous.md` | 6-10 | ~19 | ~1200t | Self-modifying, meta-reasoning |

**Paste into system prompt:**
```
[SYSTEM PROMPT]
You reason using structured primitives. Available patterns:

<bundle>
{paste contents of bundles/core.md here}
</bundle>

Invoke patterns with: <invoke pattern="X" session="Y"> params </invoke>
Respond with: <result pattern="X" session="Y" status="ok|err"> value </result>
```

---

## Invocation Syntax

```xml
<invoke pattern="filter" session="task-001">
  collection: [a, b, c, d, e]
  predicate: value > 2
</invoke>
```

Response:
```xml
<result pattern="filter" session="task-001" status="ok" tokens_used="45">
  Ok([c, d, e])
</result>
```

Pattern parameters come from the `G:` (Given) field in the `.yaml` spec.
Output follows the `Y:` (Yield) field contract.

---

## Using with Claude Code

**Option 1 — Inject a bundle as a system prompt:**
```bash
# In your CLAUDE.md or as a /system command:
cat implementations/reasoning/bundles/core.md
```

**Option 2 — Load individual specs on demand:**
```bash
# Load just the patterns you need:
cat implementations/reasoning/skills/level-1/map.yaml
cat implementations/reasoning/skills/level-2/result.yaml
```

**Option 3 — Reference the index for discovery:**
```bash
cat implementations/reasoning/skills/index.yaml
# Then load specific patterns based on the task
```

---

## Using Offline (Embedded in System Prompt)

For offline or air-gapped models, embed the appropriate bundle at model load time.

**Minimal footprint** (foundations only, ~1500 tokens):
```
system_prompt = open("bundles/foundation.md").read()
```

**General purpose** (foundations + core, ~5000 tokens):
```
system_prompt = open("bundles/foundation.md").read() + open("bundles/core.md").read()
```

**Full library** (all 4 bundles, ~7500 tokens):
```
for bundle in ["foundation", "core", "systems", "autonomous"]:
    system_prompt += open(f"bundles/{bundle}.md").read()
```

The model can then use `<invoke>` syntax without any API or tool registration.

---

## Using with the Orchestrator

See `../ORCHESTRATOR.md` for the full protocol, including:
- Pattern selection workflow
- Budget management (L0-L2: 200t, L3-L5: 400t, L6-L8: 800t, L9-L10: 1200t)
- Error handling (antidote → escalate → propagate)
- Agent loop protocol for L6-L10 patterns
- Convergence detection and safety bounds

**Quick start:**
```python
# 1. Load the index
index = yaml.safe_load(open("skills/index.yaml"))

# 2. Find relevant patterns
candidates = [p for p in index["primitives"] if p["class"] == "transform"]

# 3. Load the spec for the best candidate
spec = yaml.safe_load(open(f"skills/level-1/{candidates[0]['id']}.yaml"))

# 4. Invoke using the G/A/Y contract
print(f"G: {spec['G']}")
print(f"Y: {spec['Y']}")
```
"""


def write_readme():
    out_path = SKILLS_DIR / "README.md"
    out_path.write_text(README_CONTENT, encoding="utf-8")
    print(f"  skills/README.md: ~{estimate_tokens(README_CONTENT)} tokens")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=== Reasoning Skills Generator ===\n")

    # Create output directories
    SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    BUNDLES_DIR.mkdir(parents=True, exist_ok=True)

    # Collect all patterns
    print("Collecting patterns...")
    patterns = collect_all_patterns()
    print(f"  Found {len(patterns)} patterns\n")

    # Write skill files
    print("Writing skill .yaml and .agent.json files...")
    stats = write_skill_files(patterns)
    total_yaml = sum(s["yaml_tokens"] for s in stats.values())
    total_json = sum(s["json_tokens"] for s in stats.values())
    print(f"  {len(stats)} patterns × 2 files each = {len(stats)*2} files")
    print(f"  Total .yaml tokens: ~{total_yaml}")
    print(f"  Total .agent.json tokens: ~{total_json}")
    print(f"  Average .yaml: ~{total_yaml//len(stats)} tokens")
    print(f"  Average .agent.json: ~{total_json//len(stats)} tokens\n")

    # Write index
    print("Writing index.yaml...")
    write_index_yaml(patterns)
    print()

    # Write bundles
    print("Writing bundles...")
    write_bundles(patterns)
    print()

    # Write orchestrator
    print("Writing ORCHESTRATOR.md...")
    write_orchestrator()
    print()

    # Write README
    print("Writing skills/README.md...")
    write_readme()
    print()

    # Summary
    print("=== Summary ===")
    print(f"  Patterns processed: {len(patterns)}")
    by_level = {}
    for p in patterns:
        by_level.setdefault(p["level_name"], []).append(p["id"])
    for level in LEVEL_ORDER:
        if level in by_level:
            ids = by_level[level]
            print(f"  {level}: {len(ids)} patterns — {', '.join(ids)}")
    print(f"\n  Skills dir: {SKILLS_DIR}")
    print(f"  Bundles dir: {BUNDLES_DIR}")
    print(f"  Orchestrator: {REASONING / 'ORCHESTRATOR.md'}")
    print("\nDone.")


if __name__ == "__main__":
    main()
