---
reviewed: 2026-03-27
---

# Mirror — Reasoning Pattern

## Pattern
Attach a reflective layer to any reasoning system that traces every decision it makes — capturing not just what was decided but the alternatives considered, the values that drove the choice, and the biases that may have influenced it — making the system's thinking visible to itself.

## Structure
```
Given: [any reasoning system that makes decisions]
Apply: [intercept each decision, record its full context, trace the decision-making process, make it available for review]
Yield: [a reasoning system that can see itself think — a journal of its own decision-making that enables genuine self-knowledge]
```

## When to Use
- When you need to understand not just what you decided but why you decided it
- When you suspect hidden biases are shaping decisions that appear rational on the surface
- When accountability requires an auditable trail of reasoning, not just outcomes
- When you want to improve your decision-making by studying your own patterns over time

## How It Works
1. Attach to a reasoning system by wrapping its decision function — every decision now passes through the mirror
2. Before each decision executes, record the context: what options were available, what information was considered, what was ignored
3. After each decision, record the outcome and the reasoning chain that led to it
4. Build a journal of decisions that can be reviewed, searched, and analyzed for patterns
5. The mirror never alters decisions — it only makes them visible. Detaching restores the original, unwatched decision process

## Example
A venture capitalist attaches a mirror to their investment decision process. Over six months, the journal reveals: they considered 200 pitches, invested in 12. The mirror shows that in 85% of rejections, the decision was made within the first 3 minutes — before the financial analysis was even presented. The stated reasoning was always financial, but the mirror's trace reveals the actual deciding factors were founder demographics and alma mater. The VC believed they were making data-driven decisions. The mirror shows they were making gut decisions and then post-hoc rationalizing them with data. This self-knowledge was invisible without the mirror — you cannot see your own blind spots by thinking harder about your thinking. You need a trace of what you actually did.

## Failure Modes
- Performance anxiety — knowing you're being watched changes how you decide, making the mirror's data unrepresentative
- Journal overload — recording every micro-decision produces so much data that patterns are lost in noise
- Mirror narcissism — becoming so fascinated by self-observation that you spend more time reviewing decisions than making them
- Selective blindness — the mirror faithfully records everything but the reviewer unconsciously skips the uncomfortable entries

## Composes With
- **empathy**: Mirror reveals how you think; empathy reveals how others experience your thinking
- **narrative**: The mirror's journal becomes raw material for constructing the story of your reasoning evolution
- **philosopher**: Use philosophical inquiry to question what the mirror reveals about your foundational assumptions

## Non-Interference & Data Integrity
Mirror intercepts every decision — making it a privileged position with high potential for harm if it malfunctions. Three constraints ensure the mirror never corrupts the system it observes:

1. **Read-only contract**: The mirror captures and records; it never modifies. If the mirror's recording mechanism fails, the decision proceeds unaffected. The mirror is outside the critical path — it observes but does not participate. Any implementation that allows the mirror to affect the observed decision has violated this contract.
2. **Journal integrity**: The journal must be append-only. No entry can be edited or deleted after the fact — only new entries can be added (e.g., corrections, annotations). A mutable journal can be used to rewrite history, defeating the mirror's purpose.
3. **Selective blindness prevention**: The mirror records all decisions in scope, not just comfortable ones. A mirror that can be configured to skip certain decision types is not a mirror — it is a performance of self-knowledge. The scope should be defined once (at attach time) and not changed during observation.

The journal's value compounds over time — a decision made today is uninterpretable in isolation but becomes meaningful in the context of a year of prior decisions. Deleting early entries to save storage is equivalent to deleting the context that makes recent decisions legible.

## Antidote
**agent** — When self-observation becomes self-consciousness that paralyzes action, detach the mirror and let the agent act autonomously. Sometimes the best decision-making happens when you're not watching yourself make decisions.
