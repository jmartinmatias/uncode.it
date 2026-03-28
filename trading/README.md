# untrade.it — Universal Trading Primitive Library

untrade.it is a universal library of trading primitives. Just as uncode.it maps computational operations, untrade.it maps the atomic units of market participation — from a single price tick to a complete trading philosophy.

This is not a trading strategy. It is a knowledge system.

## What untrade.it is

Every trade ever placed is a composition of a small set of universal primitives. A momentum equity trade, a currency carry, a volatility arbitrage, a long-term value bet — different instruments, different markets, different time horizons — but the same underlying operations: a signal identified, a position sized by risk, an entry executed, a thesis held or broken, an exit crystallized into P&L.

untrade.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of trading reasoning.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Nothing in trading exists without these. |
| L1 | Operations | 13 | What you DO in a market. Direct actions with immediate consequences. |
| L2 | Structures | 10 | Things that emerge from operations. Properties positions alone don't have. |
| L3 | Techniques | 10 | Systematic methods that predictably extract edge from markets. Each has a contract. |
| L4 | Trading Patterns | 8 | Recognizable structural templates that work across instruments and markets. |
| L5 | Strategy Types | 7 | Coherent approaches to market participation. Each a consistent system of assumptions. |
| L6 | Trading Systems | 7 | Infrastructure that makes systematic trading possible at scale. |
| L7 | Market Microstructure | 7 | How markets actually work beneath the price surface. |
| L8 | Evolution Patterns | 6 | How markets and trading change, adapt, and transform over time. |
| L9 | Philosophies | 5 | The meta-level. Why trading exists and what it means. |

**Total: 85 primitives.**

## Relationship to uncode.it

uncode.it and untrade.it are **analogous in structure but independent in content**. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps market participation.

The analogy is genuine, not superficial. Both domains involve:
- Atoms that are irreducible (price / value; edge / constant)
- Transformations that compose (entry + management + exit / apply ∘ transform ∘ result)
- Emergent structures that have properties their parts lack (portfolio / composition)
- Failure modes that are terminal (ruin / result Err with no recovery)
- Philosophies that ask why any of it matters

Every trading primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference is the intellectual core of the project. It reveals that trading and computational reasoning are two instantiations of the same underlying logic: state, transformation, evaluation, and the management of uncertainty.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct (order → result; position → state; stop → guard). Others are more revealing: edge as `constant` (the invariant that makes a strategy non-random), spread as `loss` (unavoidable friction that must be accounted for), signal as `tap` (observes without disturbing, degrades when acted upon at scale), thesis as `constant` (the invariant belief that drives every decision until it is falsified).

## How to use this library

**Load a level:** Start at L0 for foundational understanding. Start at L3 for technique reference. Start at L7 for microstructure depth.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific context.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how simple market facts become trading wisdom.

**Cross-reference:** Use the uncode.it analog to import a familiar computational concept into trading reasoning — or to discover what a trading primitive reveals about its computational counterpart.

## The fundamental claim

All trading is composition of universal primitives. A stop-loss is a `guard` with automatic `Err` recovery. Arbitrage is a `race` between two prices converging. Mean-reversion is `retry` toward the mean. A trading thesis is a `constant` that drives every decision until the market falsifies it. Position sizing is `ratio` applied to capital under risk constraint.

The primitives do not explain what makes a strategy profitable. They explain the structure within which profitability is possible — and the structure within which it is not.
