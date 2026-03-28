---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: result
---

# Outcome — L0 Assessment Primitive

## Primitive
The consequence of the assessment decision; what changes as a result of the judgment.

## Role
Outcome is the reason assessment exists. Assessment that produces no consequence — no decision, no change, no action — is activity without purpose. The outcome is what the entire assessment machinery is in service of: a hire or not-hire decision, a promotion or development plan, a pass or fail, a risk register, a product launch or redesign. Every assessment design decision should be traceable to the outcome it serves: what decision will this enable? What will change? The outcome also provides the ultimate test of assessment validity — did the judgments made predict outcomes that actually mattered? Assessment without outcome accountability is untestable and therefore improves only accidentally.

## Properties
- **Decision-linked** — outcomes are the decisions that assessment enables or recommends
- **Consequential** — outcomes have real effects on real people and organizations; this is why assessment quality matters
- **Revisable** — outcomes can be appealed or modified if the underlying assessment is challenged
- **Predictive** — the validity of an assessment is ultimately tested by whether its outcomes predict what they claim to
- **Traceable** — well-designed assessment maintains a clear chain from criterion → evidence → judgment → outcome

## Behavior
```
Given: a judgment rendered against criteria and evidence
Apply: translate the judgment into a specific decision or action
Yield: a defined consequence — hire/pass/approve/develop — with a documented rationale
```

## Interactions
- **judgment** — outcome implements the judgment; it is what happens as a result of the assessment conclusion
- **decide** — the L1 operation that translates judgment into outcome
- **appeal** — the challenge mechanism for outcomes the assessed party disputes
- **assessment-report** — the document that captures the reasoning chain from evidence to outcome
- **predictive validity** — the test of whether outcomes actually predict what the assessment claimed they would

## Failure Modes
- **Outcome detachment** — assessment process with no clear link to what decision it informs
- **Outcome creep** — using assessment outcomes for purposes they were not designed for (e.g., using a formative assessment to make summative decisions)
- **Undisclosed outcome** — assessing without telling the assessed what consequences will follow
- **Outcome substitution** — using easily measured proxies for the actual outcomes that matter
- **No-consequence assessment** — running assessments that produce data no one acts on; erodes confidence in the process

## Composes Into
- **decide** — translating judgment into outcome is the decide operation
- **assessment-report** — the document that makes outcomes transparent and contestable
- **performance-management-system** — outcome management at organizational scale
- **evidence-based-practice** — the philosophy that requires outcomes to be tracked and used to improve assessment

## uncode.it Analog
**result** — Outcome is the assessment `result` type: `Ok(pass, rationale)` or `Err(fail, reason)`. Just as a function's `result` is what the rest of the program acts on — it either proceeds with `Ok` or handles the `Err` — an assessment's outcome is what the organization acts on. The difference from pure computation is that `Err` in assessment affects a person or organization, not just a program state. This is why outcome quality — accuracy, fairness, proportionality — carries ethical weight that pure computation does not.
