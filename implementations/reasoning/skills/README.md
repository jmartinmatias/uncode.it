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
