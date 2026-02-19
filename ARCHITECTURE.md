# Auto Coding Factory — Architecture

## Philosophy

Build software from the bottom up. Start with the smallest possible code primitives (amino acids). Each primitive is:
1. **Specified** — SPEC.md defines what it does
2. **Built** — A builder agent writes the implementation
3. **Evaluated by Council** — Multiple independent agents evaluate quality, correctness, performance
4. **Optimized by Council** — Each council member proposes optimizations, synthesis picks the best
5. **Locked** — Once passing all scenarios and council approval, the primitive is frozen
6. **Inherited** — Higher-level constructs build ON TOP of locked primitives, never rewrite them

## The Council

Not one evaluator. A panel.

```
Builder produces code
        │
        ▼
┌───────────────────────────────────┐
│           THE COUNCIL              │
│                                    │
│  🔍 Correctness Agent             │
│     "Does it do what the spec says?│
│      Edge cases? Off-by-ones?"     │
│                                    │
│  ⚡ Performance Agent              │
│     "Time complexity? Space?       │
│      Can this be faster/leaner?"   │
│                                    │
│  🛡️ Security Agent                │
│     "Input validation? Injection?  │
│      Overflow? Trust boundaries?"  │
│                                    │
│  📐 Elegance Agent                 │
│     "Is this the simplest way?     │
│      Readability? Idiomatic?       │
│      Would a senior approve?"      │
│                                    │
│  🧬 Composability Agent            │
│     "Can higher levels inherit     │
│      this cleanly? Interface       │
│      surface? Side effects?"       │
│                                    │
└───────────────┬───────────────────┘
                │
                ▼
        Synthesis Agent
   "Merge the best insights.
    Produce the optimized version.
    Explain what changed and why."
                │
                ▼
        Scenario Runner
   (holdout — never seen by anyone
    except the runner)
                │
           PASS? → Lock
           FAIL? → Back to Builder
                   with council feedback
```

## Council Rules

1. **Independence** — Each council agent evaluates separately, no shared context
2. **Blind** — Council never sees SCENARIOS.md (only the Scenario Runner does)
3. **Specific** — Each agent has ONE lens, ONE job. No "general review."
4. **Constructive** — Must propose concrete improvements, not just critique
5. **Scored** — Each dimension gets a score (1-5). All must be ≥4 to pass.

## Council Scoring

| Dimension | Agent | Pass Threshold |
|-----------|-------|---------------|
| Correctness | 🔍 | ≥ 4/5 |
| Performance | ⚡ | ≥ 4/5 |
| Security | 🛡️ | ≥ 4/5 |
| Elegance | 📐 | ≥ 4/5 |
| Composability | 🧬 | ≥ 4/5 |

If ANY dimension < 4: Synthesis agent merges feedback → Builder retries.
Max 3 optimization rounds per primitive. After 3: escalate to JL.

## The Inheritance Chain

```
Level 0: Amino Acids (pure primitives)
    if_then, select, loop, guard, pipe, retry, timeout
    │
    │ locked & optimized
    ▼
Level 1: Molecules (combine 2-3 amino acids)
    validator, transformer, fetcher, matcher, emitter
    │
    │ locked & optimized
    ▼
Level 2: Proteins (combine 2-3 molecules)
    api_client, state_machine, pipeline, queue, cache
    │
    │ locked & optimized
    ▼
Level 3: Cells (combine 2-3 proteins)
    service, worker, monitor, scheduler
    │
    │ locked & optimized
    ▼
Level 4: Organs (combine cells into systems)
    auth_system, data_pipeline, event_bus, api_gateway
    │
    │ locked & optimized
    ▼
Level 5: Organisms (full applications)
    Built entirely from locked organs
    No new code — only composition + configuration
```

## Key Principle: Never Rewrite, Only Inherit

When Level 2 builds `api_client`, it imports Level 1's `fetcher`, `validator`, `transformer`.
It does NOT rewrite HTTP logic. It composes.

This means:
- Optimization at Level 0 automatically improves everything above
- A bug fix in `guard` cascades upward through `validator` → `api_client` → `service`
- The factory compounds quality over time

## Build Cycle for Each Primitive

```
1. Write SPEC.md (human or planner agent)
2. Write SCENARIOS.md (human — the holdout set)
3. Builder agent creates implementation
4. Council evaluates (5 parallel agents)
5. Synthesis agent merges feedback
6. If any score < 4: Builder retries with synthesis feedback
7. Repeat up to 3 rounds
8. Scenario Runner tests against holdout
9. All pass + all scores ≥ 4 → LOCK
10. Publish as importable module
11. Move up one level. Ask JL before ascending.
```

## Language

**Language-agnostic.** Specs define universal behavior. The factory produces implementations per target language.

Supported targets (grow over time):
- TypeScript (first target — npm ecosystem, matches OpenClaw)
- Python
- Rust
- Go
- More as needed

Each primitive has ONE spec, ONE set of scenarios, and N implementations (one per language). The spec is the truth. Implementations are projections.

## Repo Structure

```
auto-coding-factory/
├── README.md
├── ARCHITECTURE.md (this file)
├── specs/                          # LANGUAGE-AGNOSTIC
│   ├── level-0/
│   │   ├── CONSTRAINTS.md          # Shared constraints
│   │   ├── if-then/
│   │   │   ├── SPEC.md             # Universal behavior spec
│   │   │   └── SCENARIOS.md        # Holdout (language-agnostic)
│   │   ├── select/
│   │   ├── loop/
│   │   ├── guard/
│   │   ├── pipe/
│   │   ├── retry/
│   │   └── timeout/
│   ├── level-1/
│   └── ...
├── implementations/                # PER-LANGUAGE
│   ├── typescript/
│   │   └── level-0/
│   │       └── if-then/
│   │           ├── index.ts
│   │           └── index.test.ts
│   ├── python/
│   │   └── level-0/
│   │       └── if_then/
│   │           ├── __init__.py
│   │           └── test_if_then.py
│   ├── rust/
│   │   └── level-0/
│   │       └── if_then/
│   │           ├── lib.rs
│   │           └── tests.rs
│   └── go/
├── council/
│   ├── correctness.md
│   ├── performance.md
│   ├── security.md
│   ├── elegance.md
│   └── composability.md
├── reports/
│   └── level-0/
│       └── if-then/
│           ├── typescript/
│           │   ├── council-round-1.md
│           │   └── final-verdict.md
│           └── python/
└── locked/                         # Frozen, council-approved
    └── level-0/
        └── if-then/
            ├── SPEC.md             # The universal truth
            ├── typescript/         # Locked implementation
            └── python/
```

## Gate: Ascending Levels

**NEVER auto-ascend.** After all Level N primitives are locked:
1. Report to JL: "Level N complete. X primitives locked. Council scores: [summary]"
2. Wait for explicit approval before starting Level N+1
3. JL may add/modify specs for the next level based on what he sees
