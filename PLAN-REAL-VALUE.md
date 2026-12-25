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
- `scripts/publish.py` — add import rewriting + npm publish step (that script was removed on 25 Dec 2026; `scripts/build_packages.py` builds the packages)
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

## Findings from real use, 23 Nov 2026

The analysis above was written before anything had been used. This is what use has shown since. Read it before doing Track 1.

### Track 1 was tried on real projects, and did not pull

- **Built:** `scripts/build_packages.py` builds levels 0 and 1 in TypeScript into one package, `@uncode/core` (42 bricks, one entry per brick). It installs in an empty folder and the bricks' own tests pass against the installed copy. Not published.
- **The "zero cross-level imports" finding above is no longer true:** `chain` and `signature` (level 1) import `hash` (level 0). That is why it is one package and not 42.
- **Tried on counterpoint** (branch `try-uncode-timeout`, not merged): the `timeout` brick replaced a six-line hand-written time limit. It works, with the same tests passing. It is not worth it: a second dependency and a vendored file to save five lines that already worked.
- **Looked for a better spot** (retry, timeout and fallback together around an unreliable call) in counterpoint and contigo. Neither has one. counterpoint picks a provider by what is available and does not retry; contigo makes nine network calls with no retry at all.
- **These projects keep dependencies near zero on purpose:** contigo has none and no `package.json`, counterpoint has one. A package of small helpers works against that.

**Reading:** "real code people need" was a guess. In the owner's own projects, nobody needed a level 0 or level 1 brick enough to add a dependency for it. Publishing 42 small helpers to npm would measure little: that space is crowded, and small helpers are what people write by hand or get from the platform.

### What did get used

The trust column: hash, chain, record, gate, keeper. It was built because XenHub needed it (agents were marking their own tasks done), it runs there, the owner has signed a real request with it, and use has found and fixed a string of real faults. The fuller list is in `tools/gate/README.md` in xenhub.

**Reading:** the value so far is in a brick that solves a problem the owner actually has, proved and tested in several languages, not in the catalogue of small bricks.

### What this suggests

1. Do not publish `@uncode/core` yet. Keep the builder; it costs nothing and CI checks it.
2. If a package is published first, make it the trust column (chain, record, gate, keeper), where there is one real user and a real need.
3. Before building more bricks, find the next real problem in a real project and let it choose the brick, as XenHub chose the gate.
