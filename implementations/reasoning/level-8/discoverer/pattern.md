# Discoverer — Reasoning Pattern

## Pattern
Analyze an existing reasoning system to find gaps — capabilities that should exist based on composition patterns but don't yet — and propose specifications for filling them.

## Structure
```
Given: [a registry of existing reasoning capabilities and their composition patterns]
Apply: [scan for missing links, frequent compositions that lack a named capability, and structural holes]
Yield: [high-confidence gap identification with proposed specifications for new capabilities]
```

## When to Use
- When your reasoning toolkit feels incomplete but you can't articulate what's missing
- When you notice yourself repeatedly improvising the same combination of patterns
- When you want your reasoning system to grow organically based on actual needs rather than speculation
- When onboarding reveals gaps — newcomers ask for things that should exist but don't

## How It Works
1. Scan the registry and observe how existing capabilities are composed in practice
2. Look for recurring compositions that don't have a named, first-class capability — these are gaps
3. Score each gap by confidence — how often does the pattern appear? How many ecosystems use it?
4. For high-confidence gaps, propose a specification: what should this new capability do, what scenarios should it handle?
5. Merge evidence across observations — if the same gap appears twice, strengthen the signal rather than duplicating it

## Example
A software team's reasoning toolkit includes "code review," "architecture review," and "security audit," but the discoverer notices that every time they review a pull request, they manually compose all three plus "performance profiling." This four-way composition appears in 90% of pull request workflows but has no named capability. Gap identified: "PR Assessment" — a unified review that combines code quality, architectural fit, security posture, and performance impact. The discoverer doesn't just notice the gap — it proposes what the new capability should do, based on the evidence of how the composition is actually used.

## Failure Modes
- False gaps — detecting patterns that are coincidental rather than meaningful
- Low-confidence proposals — proposing new capabilities based on insufficient evidence
- Naming problems — the proposed capability exists but under a different name in the registry
- Over-discovery — finding so many gaps that the system is paralyzed trying to fill them all

## Composes With
- **observer**: Use observed composition patterns as the evidence base for gap discovery
- **genesis**: Spawn new capabilities for the discovered gaps
- **registry**: Publish discovered gaps and their specifications

## Antidote
**factory** — When discovery reveals too many gaps to pursue, use the factory's build-and-evaluate discipline to tackle one gap at a time with quality gates, rather than trying to fill everything at once.
