---
reviewed: 2026-03-27
---

# Registry — Reasoning Pattern

## Pattern
Maintain a searchable catalog of all available reasoning capabilities, their relationships, and their dependencies, enabling discovery, composition, and impact analysis before making changes.

## Structure
```
Given: [a growing collection of reasoning capabilities that need to be organized and discoverable]
Apply: [catalog each capability with metadata, track dependencies, enable search and impact analysis]
Yield: [a living map of your reasoning toolkit — what exists, what connects, what would break if something changed]
```

## When to Use
- When your reasoning toolkit has grown large enough that you can't hold it all in your head
- When you need to find the right thinking approach for a problem but don't know what's available
- When you want to understand the dependencies between reasoning patterns before modifying one
- When onboarding others into a shared reasoning system and they need to discover what's available

## How It Works
1. Publish each reasoning capability with its name, description, level, tags, and what it composes from
2. Enable search — find capabilities by semantic query ("I need something for evaluating trade-offs")
3. Track the dependency graph — which capabilities build on which others
4. Before modifying a capability, check what depends on it and what would break
5. Keep the registry alive — update it as capabilities evolve, are deprecated, or are added

## Example
A consulting firm maintains a registry of its methodologies. When a new partner joins, they search "competitive analysis" and find three registered approaches: Porter's Five Forces (tags: strategy, competition), SWOT Analysis (tags: strategy, general), and Blue Ocean Strategy (tags: strategy, innovation). Each entry shows what it composes from — Blue Ocean builds on value-curve analysis and buyer-utility mapping. Before the firm retires value-curve analysis, the registry reveals that Blue Ocean and two other methodologies depend on it. The impact analysis prevents an accidental capability loss.

## Failure Modes
- Stale registry — capabilities evolve but their registry entries don't, leading to false expectations
- Over-cataloging — tracking so much metadata that maintaining the registry becomes a burden
- Search blind spots — important capabilities that are poorly tagged and therefore never found
- A rare word that is there by accident: the search weighs letters and counts, not meaning, so one unusual word in a description can outrank several common words that were meant
- Dependency paralysis — the dependency graph becomes so interconnected that nothing can safely change

## Composes With
- **federation**: The registry tells the federation what's available for routing
- **genesis**: New capabilities spawned by genesis are published to the registry
- **discoverer**: Analyze the registry to find gaps and opportunities

## Antidote
**compose** — When the registry's overhead of cataloging and tracking becomes heavier than just combining things directly, skip the catalog and compose reasoning capabilities on the fly.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level7.lean` (`registry_*`) on a model; implementations are tested against them.
- **Refuse a malformed entry whole:** it changes nothing.
- **Search only what is live, best match first.** Since 7 Dec 2026: a word finds a word that starts the same way (five characters or more in common; a shorter word finds whole words only), a rare word counts for more than a common one, and a word in a capability's name counts twice. A word that is in no entry changes nothing. Equal scores keep the order the entries came in.
- **Never hand out a retired entry,** by search or by name.
- **Work out who depends on what from the catalog as it is now,** not from what was recorded when each entry came in.
- **Warn exactly those who depend on what a change would remove.**
