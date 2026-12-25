---
reviewed: 2026-03-27
---

# Observer — Reasoning Pattern

## Pattern
Watch multiple reasoning ecosystems over time, detect recurring composition patterns and usage trends, and generate insights about what's emerging, what's declining, and what should be merged or retired.

## Structure
```
Given: [multiple reasoning ecosystems operating over time]
Apply: [monitor usage patterns, detect recurring compositions, identify deprecation candidates and merge opportunities]
Yield: [structural insights about how reasoning capabilities are actually being used and evolving]
```

## When to Use
- When you have enough reasoning history to detect patterns in how you think
- When you suspect some thinking approaches are redundant and could be consolidated
- When you want to discover emergent reasoning strategies that weren't explicitly designed
- When you need to decide which reasoning capabilities to invest in and which to retire

## How It Works
1. Attach to one or more reasoning ecosystems and begin recording how capabilities are composed and used
2. After sufficient observation, analyze frequency patterns — which capabilities appear together repeatedly?
3. Identify high-frequency compositions as potential merge candidates — if two things are always used together, they might be one thing
4. Identify low-usage capabilities as deprecation candidates
5. Generate insights with confidence scores — let the patterns speak before making recommendations

## Example
An organization observes its decision-making processes over a year. The observer notices: "risk assessment" and "stakeholder analysis" are composed together in 85% of cases — merge candidate. "PEST analysis" has been used only twice in twelve months — deprecation candidate. "Scenario planning" and "pre-mortem" appear together with increasing frequency — emerging pattern worth naming and formalizing. These insights don't come from theory about what should be useful — they come from observing what actually is. The observer reveals the hidden structure of how the organization actually thinks, which often differs from how it says it thinks.

## Failure Modes
- Frequency bias — assuming that popular patterns are good and rare patterns are bad
- Premature pattern detection — seeing structure in noise because not enough data has accumulated
- Observer effect — the act of monitoring changes how people reason, distorting the patterns
- Missing context — two capabilities co-occur not because they're related but because the same person uses both

## Composes With
- **discoverer**: Use observed patterns to discover gaps in reasoning capability
- **governor**: Feed observational insights into rule evolution for the reasoning system
- **registry**: Update the registry based on observed usage patterns

## Observation Horizon & Bias Mitigation
Observer accumulates evidence over time. Three constraints keep it honest:

1. **Observation horizon**: Evidence older than a defined window decays in weight. A pattern that was common two years ago but rare now should not drive current recommendations. The horizon prevents past patterns from overwhelming present reality.
2. **Minimum sample size**: A pattern observed fewer than N times does not reach the confidence threshold for a recommendation. Single occurrences are noise; the observer waits for signal.
3. **Observer effect awareness**: The act of publishing observations changes behavior. When teams know they're being observed, they may modify their patterns in ways that reflect measurement awareness rather than genuine practice. Observer should account for this by validating patterns against cases where teams were unaware they were being measured.

Observer's insights are descriptive, not prescriptive. "This is how the system currently behaves" is not the same as "this is how it should behave." The prescriptive layer belongs to governor and discoverer — observer supplies evidence, not recommendations.

## Antidote
**philosopher** — When observation only tells you what is happening, you need philosophical inquiry to ask whether what's happening is what should be happening.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level8.lean` (`observer_*`) on a model; implementations are tested against them.
- **Call it a pattern only when it comes back often enough,** counted once per place it is seen.
- **Suggest merging only what comes together very often and does the same kind of job.**
- **Suggest retiring what almost nothing uses.**
- **Call a number odd only when it is more than two deviations from the mean of them all, itself included;** moving every number alike changes nothing.

By arithmetic, not yet proved in Lean: three numbers are the fewest it computes for, six the fewest it can call one odd among, because of n numbers none is more than √(n - 1) deviations from their mean, which is two at five. With five or fewer, "nothing odd" says nothing.
