---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: tap
---

# Continuous vs. Periodic — L4 Assessment Primitive

## Primitive
Continuous: always-on lightweight signals; periodic: intensive formal events. Effective systems combine both.

## Role
The continuous/periodic distinction addresses the frequency and intensity of assessment events. Periodic assessment concentrates evaluation into defined moments — the annual review, the certification exam, the quarterly compliance audit. Continuous assessment distributes evaluation across time — the daily check-in, the real-time performance dashboard, the ongoing peer feedback. Both have genuine strengths. Periodic assessment creates accountability events that organizations and individuals orient to; continuous assessment provides timely signals before problems become crises. The research on annual performance reviews (e.g., Culbertson et al.) shows they are both unreliable (recall bias dominates) and demotivating. The movement toward continuous assessment addresses this, but continuous systems without periodic synthesis lose accountability structure. Effective systems use continuous signals and periodic reviews that synthesize them.

## Properties
- **Frequency spectrum** — assessment exists on a spectrum from real-time to annual
- **Signal-intensity trade-off** — higher frequency typically means lighter-weight signals; lower frequency means more intensive evaluation
- **Synthesis-requiring** — continuous signals require periodic synthesis to be actionable
- **Trust-enabling** — continuous assessment enables early intervention before periodic checkpoints
- **Infrastructure-intensive** — continuous assessment systems require significant organizational infrastructure

## Behavior
```
Given: an assessment domain
Apply: continuous — design lightweight ongoing signals (check-ins, dashboards, peer tags)
       periodic — design intensive synthesis events (reviews, audits, certifications)
Yield: a combined system where continuous signals inform periodic reviews and periodic reviews validate continuous signals
```

## Interactions
- **formative-vs-summative** — continuous maps to formative; periodic maps to summative
- **feedback** — continuous assessment generates ongoing feedback
- **end-of-annual-review** — the evolution pattern that describes the shift from periodic-only to continuous
- **performance-management-system** — PM systems are increasingly combining both patterns

## Failure Modes
- **Surveillance disguised as assessment** — continuous monitoring without genuine assessment purpose
- **Continuous without synthesis** — ongoing signals but no periodic consolidation; data accumulates without insight
- **Periodic without continuous** — annual reviews that rely on year-old recall rather than documented evidence
- **Signal overload** — continuous assessment generates too many signals to act on meaningfully

## Composes Into
- **performance-management-system** — PM systems balance continuous feedback with periodic reviews
- **end-of-annual-review** — the evolution toward continuous assessment
- **continuous-assessment** — the L8 evolution pattern describing the organizational shift
- **organizational-health** — organizational health monitoring requires continuous assessment infrastructure

## uncode.it Analog
**tap** (at different frequencies) — Continuous assessment is a high-frequency `tap` stream: a signal is collected at each interaction. Periodic assessment is a low-frequency `tap` with a `reduce` at the collection point: signals are gathered, then synthesized at the review moment. An effective combined system is `stream.tap(continuous_signal).window(periodic_period).reduce(synthesis_fn)` — continuous taps feeding periodic reduction windows. The synthesis is what makes continuous data actionable at the organizational level.
