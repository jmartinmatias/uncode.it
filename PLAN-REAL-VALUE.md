# Plan: uncode.it — Real Value Use Cases

## Context

uncode.it has 90 primitives × 3 languages = 270 implementations across 11 levels, all tested and scored 5.0/5.0. But nobody can use it — nothing is published, no CLI exists, no documentation beyond the README. The gap is between "impressive architecture" and "thing developers install and use."

## Analysis: Where's the Real Value?

| Use Case | Value | Effort | Verdict |
|----------|-------|--------|---------|
| **Developer Library** (publish L0-L3 to npm/PyPI) | HIGH — real code people need | LOW — infra exists | **DO THIS FIRST** |
| **Dark Factory CLI** (spec → code pipeline) | HIGH — novel IP | MEDIUM | **DO THIS SECOND** |
| Code Gen / Scaffolding | MEDIUM | HIGH (needs libs published first) | Later |
| Educational Platform | MEDIUM | HIGH (needs website) | Later |
| AI Agent Framework | LOW (crowded space) | HIGH | Skip |

## Recommended Plan: Two Tracks

### Track 1: Publish L0-L3 as `@uncode/*` npm packages

**Why TypeScript first:** largest ecosystem, fastest to visibility, code is clean ESM.

**Key finding:** L0-L1 have ZERO cross-level imports → independently publishable. L2-L3 have minimal deps.

#### Steps

1. **Create `scripts/build_packages.py`**
   - Copies implementations to `packages/typescript/{name}/`
   - Rewrites relative imports (`../../level-2/result/index` → `@uncode/result`)
   - Generates `package.json`, `tsconfig.json` per primitive
   - Generates `README.md` from `specs/level-{N}/{name}/SPEC.md` + examples from test files

2. **Publish L0 (19 packages, zero deps)**
   - Register `@uncode` npm org
   - `@uncode/compose`, `@uncode/curry`, `@uncode/identity`, etc.
   - Version: `0.0.1`

3. **Publish L1 (21 packages)**
   - `@uncode/pipe`, `@uncode/retry`, `@uncode/filter`, etc.

4. **Publish L2-L3 with peerDependencies**
   - `@uncode/circuit-breaker`, `@uncode/cache`, `@uncode/router`
   - peerDeps on the L0-L1 packages they compose

5. **Create `@uncode/core` meta-package**
   - Re-exports L0-L2 as a single install

#### Key files to modify
- `scripts/publish.py` — add import rewriting + npm publish step
- `package.json` (root) — add workspace config

### Track 2: Dark Factory CLI (`uncode` command)

The council evaluation pipeline (council_runner.py) is the real novel IP. Package it as a standalone tool.

#### Steps

1. **Create `cli/` directory** with:
   - `cli/uncode.py` — entry point
   - `cli/evaluate.py` — extracted from `council_runner.py` (score any code against a spec)
   - `cli/generate.py` — extracted from `planner.py` (generate impl from spec)

2. **Commands:**
   ```
   uncode evaluate --file ./cache.ts --spec ./spec.md    → 5-dimension scores
   uncode generate --spec ./my-spec.md --lang typescript  → implementation
   uncode factory --spec-dir ./specs/ --auto              → full pipeline
   ```

3. **Publish to PyPI** as `uncode-factory`

4. **GitHub Action wrapper** — "Run the uncode council on this PR"

#### Key files
- `scripts/council_runner.py` — the EVAL_PROMPT + fix loop to extract
- `scripts/planner.py` — spec generation logic
- `council/` — evaluation criteria (the rubrics)

## What NOT to publish
- L4-L10: interesting as demos but not useful as npm packages (nobody `npm install`s an "auth-system")
- Don't build a website yet — npm presence IS discoverability
- Don't try all 3 languages at once — TS first, prove value, expand

## Verification
1. `npm install @uncode/compose` in a fresh dir → import and call `compose(f, g)(x)`
2. `npm install @uncode/circuit-breaker` → use as Express middleware
3. `pip install uncode-factory && uncode evaluate --file ./code.ts --spec ./spec.md` → get scores
4. Run existing test suites against published packages (not source imports)
