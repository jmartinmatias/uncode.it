---
reviewed: 2026-03-27
---

# API Gateway — Reasoning Pattern

## Pattern
Route incoming questions or problems to the appropriate specialized thinking process based on the nature of the request.

## Structure
```
Given: [a complex or ambiguous input requiring different types of analysis]
Apply: [classify the input and dispatch it to the right reasoning strategy]
Yield: [the output from the matched reasoning pathway, or a rejection if no path fits]
```

## When to Use
- When a problem could be approached through multiple disciplines and you need to pick the right one
- When triaging incoming information before committing to a line of reasoning
- When building a structured thinking system that handles diverse query types
- When you need to apply different standards of evidence depending on the domain

## How It Works
1. Receive the input and examine its surface characteristics — what kind of question is this?
2. Match the input against known reasoning routes (empirical, logical, ethical, creative, etc.)
3. Dispatch the input to the matching pathway with appropriate context
4. If no route matches, return a clear "not routable" signal rather than forcing a bad fit
5. Collect the output from the dispatched pathway and return it as the answer

## Example
A manager receives three messages: "Our server is down" (technical), "Should we enter the Asian market?" (strategic), and "Two team members are in conflict" (interpersonal). Rather than applying the same thinking to all three, the gateway pattern routes each to its proper domain — incident response for the first, market analysis for the second, conflict resolution for the third. The quality of thinking depends on routing correctly before any analysis begins.

## Failure Modes
- Misclassifying inputs and sending them down the wrong reasoning path
- Creating too many categories so that routing itself becomes the bottleneck
- Defaulting everything to a single "general purpose" route, defeating the purpose
- Failing to handle inputs that genuinely span multiple categories

## Composes With
- **auth-system**: Validate whether the thinker has the expertise to handle the routed problem
- **event-bus**: Broadcast routing decisions so other processes can react
- **notification-system**: Alert when a question cannot be routed or when routing fails

## Antidote
**identity** — When over-routing fragments a simple problem, stop classifying and just look at the thing directly.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`gateway_*`) on a model; implementations are tested against them.
- **Closed is closed:** a front door that is not open turns everyone away.
- **Check who is asking before anything else;** a stranger costs nothing and learns nothing.
- **A copy kept for one person is given only to that person.**
- **Count each caller over a moving window, not per visit.**

