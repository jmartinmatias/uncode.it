---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: watch
---

# Thesis Monitoring — L4 Investing Primitive

## Primitive
Ongoing tracking of the assumptions underlying each investment thesis; updating the view as new information arrives and triggering exit when the thesis breaks rather than when price falls.

## Role
Thesis monitoring is what separates holding from inertia. Once an investment is made, new information arrives continuously — earnings reports, competitive developments, management changes, industry dynamics. The investor must evaluate each piece of information against the thesis: does this confirm it, is it neutral, or does this break it? The key discipline is evaluating information against the thesis rather than against the price. A stock down 30% on news that doesn't touch the thesis is a buying opportunity; a stock down 10% on news that breaks the thesis is a sell.

## Properties
- **Assumption tracking** — each thesis has explicit assumptions; monitoring tracks whether assumptions are playing out as expected
- **Information triage** — not all new information is equally important; monitoring distinguishes thesis-relevant information from noise
- **Cadence** — quarterly earnings reports, annual reviews, and triggered reviews on significant news are the monitoring rhythm
- **Pre-written exit conditions** — the thesis document specified conditions under which to exit; monitoring determines whether those conditions have been met
- **Two failure modes** — false negative (holding when thesis has broken) and false positive (exiting when thesis is temporarily stressed but intact)
- **Price-independent evaluation** — monitoring evaluates the business against the thesis; price is informative but not determinative

## Behavior
```
Given: a portfolio position with a written thesis and documented assumptions
Apply: review each significant new development against the thesis; classify as confirming, neutral, or thesis-breaking
Yield: a maintained thesis (hold or add) or a broken thesis (exit); updated confidence level in the thesis assumptions
```

## Interactions
- **thesis** — the document that monitoring tracks and evaluates
- **hold** — the operation when thesis is intact
- **exit** — triggered when thesis conditions are met or thesis is broken
- **analyze** — the operation used to evaluate new information
- **research-process** — thesis monitoring is the post-investment phase of the research process

## Failure Modes
- **Thesis rationalization** — reinterpreting negative information as neutral or confirming; motivated reasoning that delays appropriate exit
- **Noise reactivity** — treating every piece of news as thesis-relevant; over-monitoring produces excessive trading
- **Stale thesis** — not updating the thesis when the business has genuinely evolved (positively); missing that a thesis has improved
- **Monitoring frequency mismatch** — monitoring too infrequently (missing a thesis break) or too frequently (excessive turnover from reacting to noise)

## Composes Into
- **portfolio-management** — thesis monitoring is the core activity of ongoing portfolio management
- **exit** — monitoring triggers the exit decision
- **research-process** — monitoring is the post-investment phase of the research process

## uncode.it Analog
**watch** — Thesis monitoring is `watch`: it observes the investment's state over time and triggers actions when conditions change. Like a `watch` that monitors a variable and fires a callback when it changes, thesis monitoring observes business developments and fires an exit trigger when the thesis condition changes from intact to broken. The watch is calibrated to thesis-relevant changes, not price-level changes.
