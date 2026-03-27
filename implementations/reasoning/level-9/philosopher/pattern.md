---
reviewed: 2026-03-27
---

# Philosopher — Reasoning Pattern

## Pattern
Generate fundamental questions about a reasoning system itself — its assumptions, structure, boundaries, and purpose — then simulate the consequences of changing those fundamentals.

## Structure
```
Given: [a complete reasoning system with levels, primitives, rules, and dependencies]
Apply: [question its foundations, probe its assumptions, simulate what happens if core elements are removed or changed]
Yield: [deep understanding of why the system works the way it does, and what would happen if it didn't]
```

## When to Use
- When a reasoning system works but no one can explain why it works
- When you need to distinguish load-bearing assumptions from incidental ones
- When preparing for disruption — understanding which changes would be survivable and which would be catastrophic
- When the system has grown organically and its foundational logic has never been examined

## How It Works
1. Load the complete description of the reasoning system — all its levels, primitives, dependencies, and rules
2. Generate questions that probe different aspects: Why these levels? Why these dependencies? What if this primitive didn't exist?
3. Vary the question types — structural questions, boundary questions, purpose questions, counterfactual questions
4. Simulate removals: if a critical primitive disappears, how far does the cascade reach? Is the system still viable?
5. Produce not answers but better questions — the philosopher's output is understanding, not solutions

## Example
A company has a well-established product development process. The philosopher examines it: "Why are there exactly five stages in your development pipeline? Is the 'approval gate' between stages load-bearing or ceremonial? What would happen if you removed the QA stage entirely?" Simulation: removing QA shows that 15 downstream processes depend on it — customer support, documentation, release management. The cascade is severe. But removing the 'market sizing' step shows only 2 weak dependencies. The philosopher reveals that what the company thought was its most important step (market sizing, because leadership talks about it constantly) is actually structurally peripheral, while what they treat as overhead (QA) is actually foundational. The system's self-understanding was wrong.

## Failure Modes
- Questioning paralysis — generating so many fundamental questions that action becomes impossible
- Nihilistic questioning — questioning foundations to the point of undermining confidence in a working system
- Shallow simulation — simulating removals without tracing the full cascade of consequences
- Confusing importance with visibility — assuming the most-discussed parts of a system are the most critical

## Composes With
- **synthesizer**: Use philosophical questioning to validate or challenge cross-domain insights
- **transcender**: Feed fundamental insights into the search for universal patterns
- **governor**: Philosophical analysis informs which rules should evolve and which are foundational

## Scope Limits & Paralysis Prevention
Philosophical inquiry has no natural stopping point — every answer generates new questions. Three limits prevent infinite regress:

1. **Question budget**: A philosophical pass over a system should generate at most N questions (suggested: 10–15). More questions dilute focus. The discipline is in selecting the highest-leverage questions, not generating all possible ones.
2. **Actionability filter**: Each question should be tagged: load-bearing (the answer would change what we build), interesting (the answer would deepen understanding but not change anything), or decorative (neither). Only load-bearing questions justify further investigation.
3. **Simulation depth limit**: Counterfactual simulations ("what if we removed X?") should trace consequences to at most 3 levels of dependency. Deeper simulation produces false precision — the model cannot reliably predict fourth-order effects.

The philosopher produces questions, not answers. Its output is a ranked list of load-bearing questions with their simulated consequences. The downstream system (governor, factory, or human decision-maker) decides which questions to act on.

## Antidote
**factory** — When philosophical inquiry reveals deep structural issues, stop questioning and start building. At some point, understanding must give way to construction.
