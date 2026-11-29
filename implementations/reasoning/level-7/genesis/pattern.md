---
reviewed: 2026-03-27
---

# Genesis — Reasoning Pattern

## Pattern
Analyze a problem domain to identify what reasoning capabilities are needed, then spawn new reasoning systems purpose-built for that domain — creating thinkers, not just thoughts.

## Structure
```
Given: [a domain description that requires reasoning capabilities not yet available]
Apply: [analyze what's needed, map against what exists, generate new capabilities for the gaps]
Yield: [newly spawned reasoning systems tailored to the domain]
```

## When to Use
- When you encounter a problem domain that your existing reasoning toolkit doesn't cover
- When you need to create an entire reasoning architecture for a new area, not just apply existing patterns
- When the gap between available and needed capabilities is large enough to require systematic generation
- When you want to bootstrap a new team or practice area with purpose-built thinking tools

## How It Works
1. Analyze the domain specification — what are its core concepts, relationships, and challenges?
2. Map the domain against known reasoning primitives — which existing capabilities transfer?
3. Identify gaps — what does this domain need that doesn't exist yet?
4. Spawn new reasoning capabilities for each gap, inheriting what they can from existing patterns
5. Organize the new capabilities into a coherent system with appropriate levels and dependencies

## Example
A hospital system decides to build an AI ethics review process. Genesis analyzes the domain: it involves stakeholder analysis (exists — from strategy), risk assessment (exists — from decision-making), fairness evaluation (gap), consent verification (gap), and long-term impact projection (partial — exists for financial, not ethical). Genesis spawns three new capabilities: a fairness lens that evaluates algorithmic decisions across demographic groups, a consent framework that maps data usage to informed consent, and an ethical impact projector that extends financial projection methods to social outcomes. Each is purpose-built for this domain but inherits structure from existing patterns.

## Failure Modes
- Premature spawning — creating new capabilities when existing ones could be adapted
- Domain misread — analyzing the domain superficially and missing critical requirements
- Orphan capabilities — spawning reasoning tools that don't integrate with the existing system
- Over-generation — creating too many capabilities, most of which go unused

## Composes With
- **registry**: Publish newly spawned capabilities so others can discover them
- **federation**: Add spawned capabilities to the federation for routing
- **factory**: Use the factory process to build each spawned capability to specification

## Resource Limits & Spawning Bounds
Genesis creates new reasoning systems. Without bounds, it can create unboundedly many — each consuming resources, requiring maintenance, and adding complexity to the federation.

Three constraints prevent unbounded genesis:

1. **Gap threshold**: Only spawn for gaps with confidence above a minimum threshold. Weak signals (one observation, one ecosystem) don't justify spawning. Wait for convergent evidence from multiple sources.
2. **Reuse check first**: Before spawning, verify the gap cannot be filled by adapting an existing capability. Spawning is expensive; adaptation is cheap. Genesis should be the last resort, not the first.
3. **Deprecation obligation**: When genesis spawns a new capability that supersedes an existing one, the existing capability must be scheduled for deprecation. Creating without retiring leads to capability debt — an ever-growing registry where the same problem is addressed by multiple overlapping systems.

The result of genesis is not just a new capability — it is a responsibility: the spawned capability must be maintained, evaluated, and eventually deprecated if it fails to meet its purpose.

## Antidote
**select** — When genesis wants to create new capabilities for every problem, sometimes you should instead select from what already exists and make it work, rather than building something new.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level7.lean` (`genesis_*`) on a model; implementations are tested against them.
- **Name exactly what you already have for each part, once each;** a part with nothing is a gap.
- **Every part is either covered or a gap,** and full coverage means no gap.
- **Start the new thing with what the gaps ask for,** named by their first word that means something, or with a core when nothing is asked.
- **Refuse to start from nothing, or past the limit.**
