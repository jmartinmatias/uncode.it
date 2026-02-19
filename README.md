# EsperantCode

*The universal language of code.*

Esperanto was designed to be everyone's second language — a bridge between cultures. EsperantCode is the same idea applied to software: **universal behavioral specs** that produce optimized implementations in any programming language.

## What Is This?

A coding factory that builds software from the bottom up:

1. **Amino acids** — the smallest composable primitives (`if-then`, `pipe`, `guard`, `retry`...)
2. **Molecules** — combine 2-3 amino acids into higher patterns (`validator`, `fetcher`, `transformer`...)
3. **Proteins** — combine molecules into functional units (`api-client`, `state-machine`, `pipeline`...)
4. **And up.** Each level inherits from the one below. Never rewrites.

Every primitive is:
- **Specified** in language-agnostic pseudocode
- **Built** by AI agents
- **Evaluated** by a council of 5 specialist agents (correctness, performance, security, elegance, composability)
- **Tested** against holdout scenarios the builder never saw
- **Locked** when all council scores ≥ 4/5 and all scenarios pass
- **Implemented** in multiple languages from the same spec

## The Council

No single reviewer. Five independent specialist agents evaluate every piece of code:

| Agent | Lens | Question |
|-------|------|----------|
| 🔍 Correctness | Does it work? | Edge cases, off-by-ones, error handling |
| ⚡ Performance | Is it fast? | Time/space complexity, unnecessary allocations |
| 🛡️ Security | Is it safe? | Injection, DoS, trust boundaries |
| 📐 Elegance | Is it simple? | Readability, idioms, minimal surface |
| 🧬 Composability | Does it compose? | Pure functions, generic types, pipe-friendly |

All five must score ≥ 4/5. Then scenarios (holdout set) validate behavior the builder never saw.

## The Holdout Principle

Inspired by [StrongDM's Software Factory](https://www.strongdm.com): scenarios live **outside** the codebase. The builder agent never sees them during development. This prevents "teaching to the test" — the same problem as overfitting in ML.

The builder builds to the **spec**. The scenario runner tests against **scenarios**. If it passes both, the code actually works.

## The Inheritance Chain

```
Level 0: Amino Acids      →  if-then, select, guard, pipe, loop, retry, timeout
Level 1: Molecules         →  validator, transformer, fetcher, matcher, emitter
Level 2: Proteins          →  api-client, state-machine, pipeline, queue, cache
Level 3: Cells             →  service, worker, monitor, scheduler
Level 4: Organs            →  auth-system, data-pipeline, event-bus, api-gateway
Level 5: Organisms         →  Full applications (composition only, no new code)
```

Each level is locked before the next begins. Optimization at Level 0 cascades upward through everything.

## Languages

One spec. Many implementations. Currently targeting:
- TypeScript
- Python
- Rust
- Go

## Status

🧬 **Level 0: Amino Acids** — specs written, first factory build pending

| Primitive | Spec | Scenarios | TS | PY | RS | GO |
|-----------|------|-----------|----|----|----|----|
| if-then | ✅ | 12 | ⏳ | - | - | - |
| select | ✅ | 10 | ⏳ | - | - | - |
| guard | ✅ | 10 | ⏳ | - | - | - |
| pipe | ✅ | 12 | ⏳ | - | - | - |
| loop | ✅ | 12 | ⏳ | - | - | - |
| retry | ✅ | 12 | ⏳ | - | - | - |
| timeout | ✅ | 10 | ⏳ | - | - | - |

## License

MIT
