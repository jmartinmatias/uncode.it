---
reviewed: 2026-03-27
---

# Auth System — Reasoning Pattern

## Pattern
Verify that a line of reasoning has the credentials to proceed — that it rests on legitimate premises, appropriate expertise, and justified authority.

## Structure
```
Given: [a claim, argument, or proposed action with an implicit authority]
Apply: [verify the source, check the credentials, validate the right to proceed]
Yield: [authenticated reasoning that can be trusted, or a rejection with cause]
```

## When to Use
- When evaluating whether someone (including yourself) has the standing to make a particular claim
- When an argument relies on expertise that hasn't been established
- When deciding if a conclusion has "earned" its confidence level
- When separating authorized knowledge from opinion presented as fact

## How It Works
1. Identify what authority the reasoning claims — expertise, evidence, experience, or logic
2. Check whether that authority is genuine and sufficient for the claim being made
3. If authenticated, grant the reasoning a "session" — a scope within which it can operate
4. If not authenticated, reject the reasoning with a clear explanation of what's missing
5. Periodically re-validate — authority can expire as context changes

## Example
A colleague says "We should switch to microservices — I read an article about it." Auth-system checks: Is one article sufficient authority for an architectural decision? No. The claim is rejected — not because it's wrong, but because it lacks sufficient credentials. Compare: "We should switch to microservices — we've profiled our bottlenecks, tested with a pilot service, and the team has distributed systems experience." Now the authority matches the scope of the claim.

## Failure Modes
- Appeal to authority — accepting reasoning solely because the source is prestigious
- Credential inflation — treating shallow familiarity as deep expertise
- Over-gatekeeping — rejecting valid reasoning because the source isn't "official"
- Forgetting to re-authenticate — trusting stale credentials in a changed context

## Composes With
- **api-gateway**: Authenticate before routing to ensure only valid reasoning enters the system
- **task-engine**: Only authorized steps can proceed in a multi-step reasoning workflow
- **bug-detector**: Monitor for reasoning that bypasses authentication

## Antidote
**tap** — Sometimes you need to observe and learn from unauthorized reasoning rather than blocking it. Outsider perspectives can carry legitimate insight without formal credentials.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`auth_*`) on a model; implementations are tested against them.
- **A pass that is withdrawn stays withdrawn,** whatever happens next; and a renewed pass replaces the old one.
- **Check the pass against your own records, not against what is written on it.**
- **When the rules say nothing about an action, the answer is no.**
- **Too many wrong guesses lock out the one guessing, for a while, not everyone.**

