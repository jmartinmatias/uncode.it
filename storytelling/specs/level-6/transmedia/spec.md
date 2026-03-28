---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: microservices
---

# Transmedia — L6 Storytelling Primitive

## Primitive
The system of distributing a story-world across multiple media, with each medium contributing unique content that enriches the whole.

## Role
Transmedia is not multimedia — it is not the same story told in different formats. It is the distribution of a single story-world across media, with each medium contributing content that is native to that medium and unavailable in others. The film reveals the main story arc; the novel deepens a secondary character; the game lets the audience be a character in the world; the podcast reveals the history that preceded the film. Together they constitute a world richer than any single medium could contain.

## Properties
- **Medium-specific** — each medium contributes content native to that medium, not adapted from another
- **World-additive** — each expression adds to the world rather than repeating it
- **Entry-point diverse** — audiences can enter the world through any medium
- **Coordinated** — the expressions must be coordinated to avoid contradiction and maintain coherence
- **Audience-active** — transmedia audiences actively seek content across media; they are participants, not consumers

## Behavior
```
Given: a story-world rich enough to sustain expression across multiple media
Apply: design each medium's contribution to be native to that medium and additive to the world
Yield: a story-world accessible from multiple entry points, with depth that rewards exploration across media
```

## Interactions
- Composes with: `franchise`, `story-world`, `canon`, `digital-native` — transmedia operates within franchise; it extends the story-world; canon governs consistency across media; digital-native makes transmedia distribution possible
- Conflicts with: `redundant media` — different media telling the same story; no added value from additional media

## Failure Modes
- **Repurposed content** — adapting existing content to a new medium rather than creating native content for it
- **Required viewing** — making the main story incomprehensible without accessing every medium
- **Medium mismatch** — deploying content in a medium that does not suit it
- **Incoherent world** — transmedia expressions that contradict each other or introduce incompatible world elements

## Composes Into
- `franchise` — transmedia is the multi-medium expression of a franchise
- `story-world` — transmedia is how story-worlds achieve maximum depth
- `immersive` — the evolution era that extends transmedia into physically immersive experiences

## uncode.it Analog
**microservices** — Transmedia is a narrative `microservices` architecture: a system of independent services (media expressions), each responsible for a specific domain of functionality (its medium's native content), communicating through defined interfaces (canonical world facts), collectively constituting a capability no single service could provide. Just as microservices enable systems that are more scalable and specialized than a monolith, transmedia enables worlds that are richer and deeper than any single medium can contain.
