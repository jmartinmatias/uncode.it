---
reviewed: 2026-03-27
---

# Empathy — Reasoning Pattern

## Pattern
Build a model of another mind by observing its interactions over time — inferring its expertise, preferences, goals, and unspoken needs — then adapt your reasoning to serve that mind rather than your own.

## Structure
```
Given: [a series of interactions with another reasoning agent over time]
Apply: [observe patterns, infer expertise level, detect preferences, project goals from behavioral sequences]
Yield: [a living model of another mind that enables you to reason on their behalf, anticipate their needs, and communicate in their language]
```

## When to Use
- When effective reasoning requires understanding what someone else knows, values, and is trying to accomplish
- When the same information must be presented differently to different people based on their context
- When you need to anticipate needs rather than just respond to explicit requests
- When misunderstandings keep recurring because you're reasoning from your own perspective instead of theirs

## How It Works
1. Observe each interaction — what did the person request, in what context, what was the outcome, how satisfied were they?
2. Over multiple interactions, infer expertise level in different domains (novice, competent, advanced, expert)
3. Detect preferences from behavioral patterns — do they consistently choose the concise option? The thorough one? The visual one?
4. Project goals from sequences of actions — "created schema, added migration, seeded data" implies a goal of building a data layer
5. Maintain the model as a snapshot, not a live reference — protect it from corruption while keeping it updated with new evidence

## Example
A senior engineer mentors three junior developers. Without empathy, they give the same explanation to all three. With empathy, their model reveals: Developer A has strong backend experience but is new to frontend — explain React by analogy to server-side rendering patterns they already know. Developer B learns best from examples, not theory — skip the conceptual overview and show working code. Developer C is building toward a specific project goal (a real-time dashboard) even though they're asking about individual technologies — connect each lesson to that larger goal. The empathy pattern doesn't just personalize communication — it reveals that Developer C's individual questions are actually one coherent project in disguise, a goal the developer themselves hasn't fully articulated yet.

## Failure Modes
- Projection — filling the model with your own preferences and beliefs instead of actually observing the other person
- Stereotyping — inferring from category membership (role, age, background) instead of from actual behavior
- Stale models — continuing to treat someone as a novice long after they've become expert
- Empathy as manipulation — using the model to persuade rather than to serve
- Overconfidence in inference — treating your model of someone's mind as if it were their actual mind

## Composes With
- **mirror**: Mirror shows you your own reasoning; empathy builds a mirror for someone else's
- **narrative**: Empathy's model of goals and preferences feeds into the story of a relationship's evolution
- **notification-system**: Adapt how you deliver insights based on the empathy model's understanding of each recipient

## Model Validity & Manipulation Prevention
Empathy builds a model of another mind. This is high-risk: the model can be wrong, can become stale, and can be weaponized. Three constraints protect both the model and the modeled:

1. **Observation-only inference**: The model must be built from observed behavior, not from category membership (role, demographic, background). Using category membership to pre-populate the model is stereotyping, not empathy. Every inference must be traceable to a specific observed interaction.
2. **Confidence decay**: Inferences decay in confidence over time unless reinforced by new observations. An expertise assessment made 18 months ago without update should be treated as low-confidence. Stale inferences are worse than no inference — they create false certainty.
3. **Consent and use boundary**: The empathy model must only be used to *serve* the modeled person — to communicate more effectively, to anticipate genuine needs. Using the model to persuade, manipulate, or exploit vulnerabilities crosses a fundamental ethical line. The test: would the modeled person consider the use of their model beneficial to them?

The empathy model is a responsibility, not a tool. It should be held lightly, updated frequently, and used only in ways the modeled person would endorse.

## Antidote
**identity** — When empathy's model becomes so elaborate that you're responding to your theory of someone rather than to what they actually said, return to identity: receive their words exactly as stated, without interpretation through your model.
