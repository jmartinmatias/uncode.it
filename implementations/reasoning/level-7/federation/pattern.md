---
reviewed: 2026-03-27
---

# Federation — Reasoning Pattern

## Pattern
Coordinate multiple independent reasoning systems by routing problems to the system best equipped to handle them, while maintaining a shared governance layer across all participants.

## Structure
```
Given: [a problem that could be addressed by multiple specialized reasoning systems]
Apply: [identify which system's capabilities match the problem, route to it, manage the collective]
Yield: [a solution from the best-matched system, with federation-level coordination]
```

## When to Use
- When no single reasoning approach covers the full problem space and you need to coordinate specialists
- When different problems require fundamentally different reasoning architectures
- When you want to add or remove reasoning capabilities without disrupting the whole system
- When the problem space spans multiple domains that each have their own mature approaches

## How It Works
1. Register each reasoning system with its declared capabilities — what languages of thought does it speak, what levels of complexity can it handle?
2. When a problem arrives, match it against registered capabilities
3. Route the problem to the best-matched system and let it work autonomously
4. If no system matches, surface this as a gap rather than forcing a bad fit
5. Manage the pool — add new systems, remove outdated ones, prevent overload

## Example
A multinational corporation's leadership faces decisions spanning finance, technology, regulation, and culture. Rather than having one advisory board try to handle everything, they federate: the finance advisory handles capital allocation, the technology council handles architecture decisions, the regulatory team handles compliance, and the culture team handles organizational design. When a question arrives — "Should we acquire this startup?" — it gets routed to finance for valuation, technology for integration feasibility, regulatory for antitrust risk, and culture for team compatibility. Each operates autonomously within its domain. The federation's value is in the routing and coordination, not in any single advisory body.

## Failure Modes
- Routing failures — sending problems to the wrong specialist because capabilities were poorly declared
- Gaps between specialists — problems that fall between domains and no system claims them
- Federation overhead — the coordination layer becomes so complex it slows everything down
- Autonomy erosion — the federation starts dictating how individual systems should work internally

## Composes With
- **registry**: Track which reasoning systems exist and what they can do
- **genesis**: Spawn new reasoning systems when the federation identifies capability gaps
- **governor**: Apply evolving rules across the entire federation

## Stability & Circuit Breaking
A federation of reasoning systems has emergent failure modes that no individual system has:

1. **Cascade failure**: One overloaded system delays responses, causing the federation to route more work to it (as it appears "available" but slow), which increases load further. Prevent this with load-aware routing that considers both capability match and current capacity.
2. **Routing loops**: A problem that matches no specialist may be routed repeatedly as the federation tries to find a home for it. The federation must detect unroutable problems and surface them as explicit gaps rather than cycling.
3. **Circuit breaking**: When a member system fails repeatedly, the federation must stop routing to it — temporarily at first (half-open), then permanently if failures persist. A failing system that the federation keeps routing to poisons the entire response pool.

The federation's governance layer must operate independently of its member systems. If governance is handled by a member, that member becomes a single point of failure for the entire federation.

## Antidote
**agent** — When federation's distributed coordination creates too much overhead, deploy a single autonomous agent that handles the problem end-to-end, even if imperfectly.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level7.lean` (`federation_*`) on a model; implementations are tested against them.
- **Refuse a member you cannot tell apart, or one that can do nothing:** it changes nothing.
- **Send work nowhere only when no one able is available;** being busy only orders the able ones.
- **Give the work to the best fit, and break ties by who came first.**
- **Count the work on the one who got it, and on no one else.**
- **After a check, mark exactly those who failed it.**
