---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: test-suite
---

# Due Diligence — L4 Investing Primitive

## Primitive
Systematic investigation of an investment before committing capital; a structured process covering business quality, financial health, management integrity, competitive position, risk factors, and valuation.

## Role
Due diligence is the investor's pre-flight checklist. It does not eliminate uncertainty — uncertainty is irreducible in investing — but it ensures that the uncertainty the investor is accepting is understood, and that the investment has been tested against the key dimensions that drive investment success and failure. Proper due diligence takes days to weeks for a single investment; the investor who skips it substitutes luck for analysis. Proper due diligence also generates the thesis: the research process must culminate in a specific, written investment case.

## Properties
- **Systematic scope** — covers business model, financial statements, competitive dynamics, management assessment, risk identification, and valuation; no dimension is optional
- **Primary source reliance** — reads 10-Ks, proxy statements, earnings transcripts, court filings, industry surveys; does not rely solely on analyst summaries
- **Red flag detection** — specifically looks for warning signs: related-party transactions, audit qualifications, earnings that don't convert to cash flow, management turnover
- **Peer comparison** — evaluates the target against its comparable peers to identify relative advantages and disadvantages
- **Checklist implementation** — uses a standardized checklist to ensure coverage; the standard checklist prevents important questions from being skipped under time pressure
- **Documentation requirement** — due diligence findings are documented; the written record enables consistent decision-making and honest post-mortem

## Behavior
```
Given: an investment candidate that has survived screening
Apply: systematic investigation across business quality, financials, management, competitive position, risks, and valuation
Yield: a documented due diligence package with findings in each dimension and a final investment thesis with explicit assumptions and falsification conditions
```

## Interactions
- **analyze** — the core operation within due diligence
- **DCF-valuation** — the quantitative output of due diligence
- **investment-thesis** — the culminating output; due diligence feeds the thesis
- **fundamental-analysis** — the primary technique used within due diligence
- **research-process** — due diligence is the deep investigation stage of the research process

## Failure Modes
- **Confirmation diligence** — performing due diligence to confirm a decision already made; selectively examining evidence that supports the investment
- **Scope narrowing** — completing financial analysis while skipping competitive analysis or management assessment; one missed dimension can destroy the investment case
- **Speed pressure capitulation** — rushing due diligence under time pressure ("the stock is moving"); time pressure produces poor diligence
- **Expert outsourcing** — relying entirely on sell-side analyst research or expert network calls; the investor must form their own primary view

## Composes Into
- **investment-thesis** — due diligence produces the investment thesis
- **research-process** — due diligence is the central stage of the research process
- **portfolio-construction** — investment quality from due diligence feeds into portfolio construction decisions

## uncode.it Analog
**test-suite** — Due diligence is a `test-suite` for the investment thesis: a comprehensive set of tests (business quality test, financial health test, management integrity test, valuation test) that the investment must pass before capital is committed. Like a test suite that systematically exercises a system against all important cases, due diligence exercises the investment against all important risk and quality dimensions. The investment "passes" when all tests are satisfied; failure of any critical test is a reason not to invest.
