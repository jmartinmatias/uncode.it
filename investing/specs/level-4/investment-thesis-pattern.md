---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: spec
---

# Investment Thesis (Pattern) — L4 Investing Primitive

## Primitive
The structured case for why a specific investment will produce returns: a written document specifying the variant view, the catalyst, the valuation anchor, and the conditions under which the thesis is wrong.

## Role
The investment thesis pattern is the investor's most important pre-commitment device. Written before the investment is made and consulted at every subsequent hold/exit decision, it answers four questions: (1) What does the market believe about this asset? (2) Why are we different? (3) What event or process will close the gap between price and value? (4) When is this thesis wrong? A thesis that cannot answer all four questions is not a thesis; it is a speculation. The thesis is the specification for the investment — what it is supposed to do and how you will know if it is doing it.

## Properties
- **Variant view** — must specify what the investor believes that the market does not; consensus views produce consensus returns
- **Catalyst** — what event or process will cause price to converge to value: earnings recovery, management change, spin-off, multiple re-rating, market recognition
- **Valuation anchor** — estimated intrinsic value and current price; the margin of safety is explicit
- **Falsification conditions** — specific developments that would prove the thesis wrong; written in advance, before the emotional attachment to being right
- **Time horizon** — when is the thesis expected to resolve; this is not a hard deadline but an expectation for planning
- **Pre-position writing** — the thesis must be written before the position is established; post-hoc rationalization does not count

## Behavior
```
Given: an investment candidate that has passed screening and analysis
Apply: write the thesis document answering variant view, catalyst, valuation, falsification conditions, and time horizon
Yield: a written pre-commitment that drives all subsequent hold/add/exit decisions and enables honest post-mortem after exit
```

## Interactions
- **thesis** (L2) — the structure; the pattern is how it is formally constructed
- **due-diligence** — the process that produces the evidence for the thesis
- **analyze** — the operation that generates the analytical content of the thesis
- **thesis-monitoring** — the pattern that tracks whether the thesis remains valid
- **exit** — triggered when thesis conditions are met or violated

## Failure Modes
- **Post-hoc thesis construction** — buying on instinct, then writing a thesis to justify the decision already made
- **Unfalsifiable thesis** — writing conditions that are so vague no outcome would actually trigger exit
- **Thesis drift** — gradually modifying the thesis to match what has happened rather than what was expected
- **Catalyst indefiniteness** — writing "the market will eventually recognize the value" without specifying what will cause that recognition

## Composes Into
- **due-diligence** — the thesis is the output that due diligence produces
- **thesis-monitoring** — the pattern that tracks the thesis over the holding period
- **portfolio-management** — investment theses are managed within the portfolio management system
- **research-process** — thesis construction is the culminating step of the research process

## uncode.it Analog
**spec** — The investment thesis is a `spec`: a formal specification of what the investment should do, under what conditions it succeeds, and what would constitute failure. Like a software specification that defines inputs, outputs, and acceptance criteria before implementation, the investment thesis defines the expected behavior of the investment before capital is committed — and provides the test cases (falsification conditions) for evaluating its performance.
