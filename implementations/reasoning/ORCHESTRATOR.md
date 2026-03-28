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
