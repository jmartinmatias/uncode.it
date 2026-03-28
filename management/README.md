# unmanage.it — Universal Management Primitive Library

unmanage.it is a universal library of management primitives. Just as uncode.it maps computational operations and uncooking.it maps culinary operations, unmanage.it maps the atomic units of coordinating people toward shared goals — the irreducible concepts from which all management knowledge is assembled.

This is not a leadership book. It is a knowledge system.

## What unmanage.it is

Every act of management is a composition of a small set of universal primitives. A quarterly planning cycle and a one-on-one conversation and a performance improvement plan and an organizational redesign — different contexts, different tools, different scales — but the same underlying operations: authority scoped and delegated, information gathered and acted on, people developed and sometimes released, outcomes defined clearly enough to know when they're achieved.

unmanage.it names and specifies those primitives precisely. Each has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of management reasoning.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. Nothing in management exists without these. |
| L1 | Operations | 13 | What managers DO. Direct actions that change the system. |
| L2 | Structures | 10 | Recurring forms that organize operations into repeatable patterns. |
| L3 | Techniques | 10 | Named methods with known contracts; systematic approaches to recurring problems. |
| L4 | Patterns | 8 | Recurring configurations that appear across organizations and contexts. |
| L5 | Roles | 7 | The distinct management positions, each with its own scope and epistemology. |
| L6 | Systems | 7 | Org-wide machinery; coordinated processes that produce consistent behavior. |
| L7 | Schools | 7 | Coherent theoretical frameworks for understanding what management is and does. |
| L8 | Evolution | 6 | How management practice changes as work itself changes. |
| L9 | Philosophies | 5 | The meta-level. Why management exists and what it owes the people it touches. |

**Total: 85 primitives.**

## Relationship to uncode.it

uncode.it and unmanage.it are analogous in structure but independent in content. They share an architecture — levels, specs, cross-references — but operate on different ontological domains. One maps computation; the other maps the coordination of people.

The analogy is genuine, not superficial. Both domains involve:
- Atoms that cannot be reduced further (authority / guard; trust / identity)
- Transformations that compose (delegate / apply; prioritize / compare + select)
- Emergent structures that have properties their parts lack (one-on-one / stream; org-chart / dependency graph)
- Failure modes that are terminal (attrition, dysfunction, broken trust / result Err)
- Philosophies that ask why any of it matters

Every management primitive carries an `uncode_analog` field pointing to its closest uncode.it counterpart. This cross-reference reveals that managerial and computational reasoning share deep structural logic — and that insights from one domain transfer meaningfully to the other.

## The cross-reference system

Each spec contains:

```
## uncode.it Analog
**{primitive name}** — {explanation of the structural parallel}
```

Some analogies are direct: delegation is `apply` (hand a function to an agent); prioritization is `compare` + `select`; a feedback loop is `tap` with correction signal. Others reveal more: trust as `identity` (must be present for the system to run at all); the one-on-one as `stream` (a continuous relationship channel, not a series of transactions); the org-chart as a dependency graph.

## How to use this library

**Load a level:** Start at L0 for foundational concepts. Start at L3 for named technique reference. Start at L5 for role-specific context.

**Invoke a primitive:** Each spec defines exact inputs, transformations, and outputs in a `Behavior` block. Use this to reason about what a primitive does in a specific situation.

**Compose up:** Every spec lists what it composes into. Follow the chain from atom to philosophy to understand how a single act of delegation connects to a theory of organizational purpose.

**Cross-reference:** Use the uncode.it analog to import computational reasoning into management thinking — or to discover what a management primitive reveals about its computational counterpart.

## The fundamental claim

All management is composition of universal primitives. Delegation is `apply`. Prioritization is `compare` + `select`. A one-on-one is a `stream`. The performance review cycle is `retry` with adaptation. An organization chart is a dependency graph. A management philosophy is a claim about which primitives matter most, and why.

The primitives do not explain what makes management excellent. They explain the structure within which excellence is possible — and, by naming the failure modes precisely, why management so often falls short.
