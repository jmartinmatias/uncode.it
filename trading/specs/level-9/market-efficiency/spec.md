---
reviewed: 2026-03-28
level: L9
type: philosophy
uncode_analog: halting-problem
---

# Market-Efficiency — L9 Trading Primitive

## Primitive
The meta-question of whether financial markets consistently price assets correctly, and if not, where and why systematic mispricings persist; the philosophical foundation of every active trading strategy.

## Role
Market efficiency is the prior that every trader must hold. The efficient market hypothesis (EMH) — in its strongest form — says all information is already in the price; there is no edge; all active management is noise. If this were completely true, trading is economically irrational. In its weak form, efficiency says that past prices cannot predict future prices; only private information provides advantage. The empirical truth is somewhere between: markets are mostly efficient in liquid assets over long horizons, but not perfectly efficient; specific anomalies persist long enough to be exploited before being arbitraged away.

## Properties
- **Weak form** — past price information is already reflected in current price; technical analysis has no predictive power
- **Semi-strong form** — all publicly available information is already reflected in price; only private information or better analysis of public information provides edge
- **Strong form** — all information, including private, is reflected in price; no one can consistently beat the market
- **Anomaly persistence** — documented anomalies (value, momentum, size, quality) persist despite being widely known; suggests incomplete efficiency or risk premia
- **Adaptive markets** — markets are not statically efficient or inefficient; efficiency evolves as participants adapt; edges appear, are discovered, are competed away, and new edges emerge

## Behavior
```
Given: a belief about the degree of market efficiency in a specific asset class and time horizon
Apply: calibrate the search for edge to where efficiency is lowest:
       less covered assets, less liquid markets, longer horizons, alternative data not yet priced
Yield: a theory of where edge might exist; a hypothesis to test; an expectation about edge durability
       — the belief about efficiency determines where to look, not whether to look
```

## Interactions
- **edge** — market efficiency theory determines what kinds of edge are possible and how durable they are
- **alpha** — alpha exists where markets are inefficient; alpha persistence depends on the source of inefficiency
- **signal** — signals exploit specific inefficiencies; their half-life is determined by how quickly the market adapts
- **passive-rise** — the growth of passive investing creates a feedback loop: efficiency reduces active edge, driving more passive, which may reduce efficiency

## Failure Modes
- **Efficiency dogmatism** — assuming markets are fully efficient and no edge exists; this is an empirically false extreme; anomalies are documented and persistent
- **Efficiency denial** — assuming markets are so inefficient that any pattern is exploitable indefinitely; competing capital eliminates most persistent edges
- **Meta-level confusion** — acting as if you know whether a specific market is efficient or not; this is a hypothesis, not a fact; it must be tested
- **Tautology trap** — "all edges are eventually arbitraged away; therefore no current strategy has genuine edge"; unfalsifiable and thus non-useful

## Composes Into
- **edge-or-exit** — market efficiency defines the philosophical context for edge-seeking
- **research-pipeline** — the theory of market efficiency guides where research should focus
- **market-as-teacher** — the market's P&L is the evidence about local efficiency that matters most

## uncode.it Analog
**halting-problem** — Market efficiency is the halting problem of trading: you cannot know in advance whether a given strategy will generate positive returns indefinitely (the computation halts with profit) or will eventually fail (the computation runs forever without result). Just as the halting problem establishes that there is no general algorithm for determining whether an arbitrary computation terminates, there is no general method for determining whether an arbitrary trading strategy will continue to generate alpha — only live testing over time provides evidence.
