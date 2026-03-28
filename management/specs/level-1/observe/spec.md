---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Observe — L1 Management Primitive

## Primitive
See what is actually happening, not what is reported or assumed.

## Role
Observation is the highest-fidelity information-gathering operation available to managers, and also the most limited in scale. What a manager directly perceives — behavior in meetings, energy level in a room, the actual code or customer call or design — carries an accuracy that filtered reports cannot match. The challenge is that observation is expensive (requires presence) and limited (one manager can directly observe a small fraction of what a team does). Management-by-walking-around is not nostalgia; it is the recognition that the management information system is structurally biased toward good news and away from operational reality.

## Properties
- **High fidelity** — direct observation has minimal distortion compared to second-hand reports
- **Expensive** — requires physical or synchronous presence; does not scale without deliberate investment
- **Observer-effect risk** — behavior changes when people know they are being observed; the signal is partly contaminated
- **Non-judgmental requirement** — observing for learning requires suspending evaluation during the observation
- **Triangulation value** — observations across multiple contexts and moments are much more valuable than single observations

## Behavior
```
Given: a team or process that the manager needs to understand accurately
Apply: direct observation across multiple contexts (meetings, informal conversations, work products, customer interactions)
Yield: a current, high-fidelity picture of actual behavior and conditions, unmediated by the organizational telephone game
```

## Interactions
- **information** — observation is the primary source of high-fidelity information
- **feedback-loop** — observation reveals what feedback to give; loop is closed by communication back to the team
- **management-by-walking-around** — the pattern of making observation systematic and regular
- **skip-level** — observing at a level removed from direct reports; accessing information that filters out

## Failure Modes
- **Observation avoidance** — manager relies entirely on reports and dashboards; loses touch with operational reality
- **Selective observation** — always present when things are going well; never sees problems at their source
- **Hawthorne contamination** — manager's presence so distorting that observed behavior bears no resemblance to normal
- **Observation without action** — manager observes problems and does nothing; destroys credibility and trust

## Composes Into
- **management-by-walking-around** — observation made systematic
- **feedback-loop** — observation produces the signal that drives feedback
- **blameless-postmortem** — post-event observation and reconstruction

## uncode.it Analog
**tap (non-distorting witness)** — Observe is the ideal tap: a read operation that ideally sees the system's state without changing it. Just as a tap in a stream reads values without consuming them, good observation gathers information without distorting the system being observed. The Hawthorne effect is the management equivalent of a tap that mutates what it reads — the observation changes the thing observed, and the reading becomes unreliable.
