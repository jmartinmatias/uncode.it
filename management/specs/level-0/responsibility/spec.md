---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: result
---

# Responsibility — L0 Management Primitive

## Primitive
Accountability for outcomes, regardless of who performed the work.

## Role
Responsibility is the ownership primitive. It names who answers when an outcome is good or bad — independent of who executed the tasks. This distinction (responsibility vs. doing) is what makes delegation possible: a manager can hand off work while retaining responsibility, or hand off both. Responsibility without a named owner is not responsibility — it is diffusion, and diffusion means nobody acts when things go wrong.

## Properties
- **Indivisibility** — an outcome has one responsible party; split responsibility is no responsibility
- **Non-transferability of accountability** — work can be delegated; ultimate accountability stays with the named party
- **Scope-defined** — responsibility is always for something specific; vague responsibility is ineffective
- **Consequence-bearing** — responsibility only functions if the responsible party bears real consequences for failure
- **Upward propagation** — responsibility for a team's outcomes belongs to the team's manager; it stacks

## Behavior
```
Given: an outcome to be achieved and an organizational actor
Apply: a responsibility assignment that names the actor as the owner of that outcome
Yield: a clear accountability structure; the actor knows they answer for this outcome; others know who to hold accountable
```

## Interactions
- **authority** — responsibility without authority to act is structurally unjust; both must be aligned
- **outcome** — responsibility is always responsibility for a specific outcome, not for activity
- **trust** — high trust enables responsibility to be meaningful; low trust means responsibility becomes blame assignment
- **decision** — the responsible party is the one whose decisions determine the outcome

## Failure Modes
- **Diffusion of responsibility** — multiple people nominally responsible; everyone assumes someone else will act
- **Responsibility without authority** — person owns the outcome but cannot direct the resources to achieve it
- **Retrospective reassignment** — responsibility claimed in success, disclaimed in failure; destroys trust
- **Activity confusion** — confusing responsibility for the task (doing) with responsibility for the outcome (results)

## Composes Into
- **performance-review** — evaluates how well a person met their responsibilities over a period
- **role-definition** — specifies the responsibilities attached to a position
- **org-chart** — makes the responsibility topology visible across the organization

## uncode.it Analog
**result** — Responsibility owns the Ok or Err of an outcome, just as a result type carries either success or failure. The manager who is responsible for a team's quarterly results holds the result type for that domain — they receive the return value, good or bad, regardless of how many functions composed to produce it.
