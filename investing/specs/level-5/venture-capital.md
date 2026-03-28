---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: power-law-sampler
---

# Venture Capital — L5 Investing Primitive

## Primitive
Invest in early-stage companies before they reach profitability; accept near-certain loss on most investments in exchange for power-law returns on the rare successes; the strategy where portfolio construction matters more than individual investment quality.

## Role
Venture capital operates under the power law: the top investment in a fund returns more than all other investments combined; the second returns more than all others combined except the top; and so on. This means the VC investor cannot optimize for avoiding losses on individual investments — the losses are inevitable and expected. Instead, VC optimizes for the right to participate in the one investment that returns the fund. This requires taking many swings (the fund model), accepting that most will miss (the loss model), and structuring the portfolio to own enough of the winners to matter when they win (the ownership model).

## Properties
- **Power law returns** — the return distribution is not Gaussian; a handful of investments generate nearly all returns; the others return zero
- **Failure expectation** — a good VC fund expects that most investments will fail to return capital; "fail fast" is a portfolio management principle, not just a startup cliche
- **Access dependency** — the best VC returns come from funding the best companies; access to great founders at early stages is the constraining resource
- **Stage risk** — early-stage investing requires accepting enormous execution, market, and technology risk that later-stage investors do not face
- **Long horizon** — VC fund cycles are 10-15 years; liquidity is effectively nil for most of this period
- **Ownership percentage** — the return on a successful investment depends on what percentage was owned at exit; dilution management across rounds is critical

## Behavior
```
Given: a capital pool committed to a VC fund
Apply: invest in a portfolio of early-stage companies across multiple sectors; support the best performers with follow-on capital; write off failures early; concentrate ownership in the power law winners
Yield: a return distribution where a small number of investments return many multiples of the fund while the majority return zero
```

## Interactions
- **diversification** — VC requires diversification across many bets because most will fail; this is a different use of diversification than in public markets
- **portfolio-construction** — VC portfolio construction is about ensuring you own enough to matter when winners emerge
- **private-market-growth** — VC funds the earliest stage of private market value creation
- **power-law** — the mathematical distribution that governs VC returns

## Failure Modes
- **Loss aversion** — avoiding investing because most investments will fail; this is the wrong metric for VC evaluation
- **Ownership dilution** — failing to follow-on into the winners; pro-rata rights must be exercised
- **Portfolio under-diversification** — too few investments to capture the power law; a 5-company portfolio likely misses all power law winners
- **Late-stage migration** — chasing "safer" later-stage investments to avoid early-stage risk; later stages price out the power law return

## Composes Into
- **private-equity** — VC is the early-stage version of private equity investing
- **private-market-growth** — VC is the primary engine of private market value creation
- **portfolio-construction** — VC requires distinctive portfolio construction logic

## uncode.it Analog
**power-law-sampler** — Venture capital is a `power-law-sampler`: it draws samples from a power-law-distributed return space where most draws are near-zero and rare draws are enormous. Like a random sampler on a Pareto distribution, the VC investor takes many samples (makes many investments) knowing that the expected value is dominated by the rare extreme events. The portfolio strategy is to take enough samples that you're statistically likely to hit at least one extreme positive outcome.
