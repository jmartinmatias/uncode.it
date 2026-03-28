# Trading Epistemology — How Trading Knowledge is Structured and Validated

Trading generates knowledge through five distinct epistemological modes. Each produces different kinds of claims, validates them differently, and fails in characteristic ways. Excellent traders operate in all five simultaneously — and never confuse them.

---

## 1. Empirical

Knowledge derived from historical price and volume data. The primary evidence base of systematic trading.

**How it generates claims:** The trader observes historical market data and identifies patterns: "Assets with the highest 12-month momentum outperform over the subsequent month." "Volatility mean-reverts after spikes." "Equities outperform bonds over 20-year periods." These claims are statistical in nature and grounded in observed historical behavior.

**How it validates them:** Empirical claims are validated by backtesting over held-out data, walk-forward analysis, and ultimately by live trading performance. The gold standard is out-of-sample performance — behavior the model has never seen. In-sample fit is not validation; it is parameter estimation.

**Its limits:** Financial markets are non-stationary: statistical properties change over time as market structure, participant composition, and macro regimes shift. A strategy that worked in 2005–2015 may stop working in 2015–2025. Historical data cannot tell you when the regime that generated it will end. The closer the lookback period, the more relevant but the less statistically significant; the longer the lookback, the more statistically robust but potentially stale.

**How it fails:** Empirical knowledge fails through overfitting (the model fits noise in historical data rather than genuine signal), data-snooping bias (testing many strategies on the same data until one passes), survivorship bias (only studying assets that survived rather than all that were traded), and regime change (historical relationships break down in new market structures).

---

## 2. Statistical

Knowledge derived from probability theory, expectancy calculation, and significance testing. The quantitative framework that converts observations into probabilistic claims.

**How it generates claims:** Statistical knowledge moves from observation to inference: "Given a win rate of 45% and an average win 2.5× the average loss, the expected value per trade is +0.475R." "Given a Sharpe ratio of 1.2 over 500 trades, there is 95% confidence this is not a random walk." These claims quantify the confidence warranted by a given evidence base.

**How it validates them:** Statistical claims are validated by the internal consistency of the mathematics and by whether the predicted distributions match observed outcomes over time. A strategy that claims a 60% win rate but produces 45% in live trading is statistically falsified.

**Its limits:** Statistical inference requires stationarity — the distribution of outcomes must be stable over the measurement period. Fat tails in financial returns mean that standard normal distribution assumptions systematically underestimate tail risk. The "law of small numbers" fallacy is endemic in trading: 50 trades is not a statistically significant sample for most strategies; most discretionary traders never generate enough trades to know whether they have edge.

**How it fails:** Statistical knowledge fails through insufficient sample size (claiming statistical significance with 20 trades), inappropriate distributional assumptions (using Gaussian VaR on fat-tailed asset returns), multiple comparison problems (testing 1,000 strategies ensures several will look significant by chance), and correlation instability (correlations that hold in normal regimes break down and often invert in crises).

---

## 3. Structural

Knowledge of how markets actually work: participant behavior, incentive structures, market microstructure, and the mechanics of price formation.

**How it generates claims:** Structural knowledge asks why, not just what: "Market makers widen spreads in volatile conditions because they cannot hedge their inventory risk as cheaply." "Passive index rebalancing creates predictable price pressure at month-end." "Retail stop-losses cluster at round numbers, creating liquidity pools that informed participants target." These claims are mechanistic — they identify the actors, incentives, and mechanics that produce observed patterns.

**How it validates them:** Structural claims are validated by mechanistic coherence (the explanation is consistent with known participant incentives) and by empirical observation (patterns predicted by the structural theory are observed in data). The best structural knowledge makes predictions about new contexts where the mechanism should apply.

**Its limits:** Market structure changes faster than almost any other domain. Regulations shift incentives; technology eliminates friction; new participants enter with new strategies. A structural understanding of the 2005 equity market is only partially applicable to 2025. Structural knowledge requires continuous updating.

**How it fails:** Structural knowledge fails when markets evolve beyond the assumed structure (the mechanism that generated an edge is regulated away or arbitraged to zero), when participant composition changes (retail dominance in meme stocks breaks structural models built on institutional behavior), or when the structural model is borrowed from another market without validating that the same mechanics apply.

---

## 4. Experiential

Pattern recognition developed through sustained observation of live markets. Intuition trained on real market behavior rather than historical data alone.

**How it generates claims:** The experienced trader observes that "this price action feels like distribution, not accumulation" or "this volatility spike is overdone; the options market is pricing fear rather than risk." These claims are partially pre-verbal — they arise from pattern recognition built over years of watching markets, losing money on specific patterns, and surviving to update the mental model.

**How it validates them:** Experiential claims are validated by outcome tracking over time: traders who claim specific intuitions must be able to demonstrate those intuitions generate positive P&L in live trading. The validation mechanism is the same as for empirical claims — live performance — but the evidence base is screen time rather than backtested data.

**Its limits:** Experience in one market regime can be actively harmful in another. A trader who learned to buy the dip through 2009–2021 may carry that pattern into a different regime where it fails systematically. Recency bias is powerful: the most recent experiences are weighted most heavily in pattern recognition, which creates characteristic errors at regime transitions.

**How it fails:** Experiential knowledge fails when accumulated pattern recognition is applied to a changed market structure (fighting the last war), when emotional experience (large gains or losses) overweights specific patterns beyond their statistical significance, or when the trader cannot separate genuine pattern recognition from confirmation bias.

---

## 5. Theoretical

Formal models of market behavior that provide frameworks for reasoning about what markets should do and why.

**How it generates claims:** Theoretical knowledge draws on efficient market theory, behavioral finance, market microstructure theory, option pricing theory, and macroeconomic models: "In a fully efficient market, risk-adjusted returns should be equal across all assets." "Volatility risk premium exists because investors are willing to pay above fair value for insurance." "Momentum exists because markets underreact to information initially and then overreact."

**How it validates them:** Theoretical claims are validated by whether they generate testable empirical predictions that hold, by whether the mechanisms they propose are coherent and consistent with observed behavior, and by whether they successfully predict out-of-sample outcomes. Theories that have survived sustained empirical attack carry more weight than untested theories.

**Its limits:** No theoretical model of markets is complete. Efficient market hypothesis is a useful approximation that systematically misses observed anomalies. Behavioral finance describes biases without providing a fully predictive framework. Option pricing models assume log-normal distributions that markets routinely violate at the tails. All models are wrong; some are useful.

**How it fails:** Theoretical knowledge fails catastrophically when practitioners mistake the model for reality: the LTCM blow-up was in part a failure of treating Black-Scholes assumptions (and historical correlation estimates) as ground truth. Theoretical knowledge also fails when practitioners use theoretical frameworks to rationalize positions rather than to test them.

---

## The court of last resort: live trading P&L over statistically significant sample

All five epistemological modes ultimately answer to the same court: does this strategy produce positive risk-adjusted returns in live trading over a statistically significant number of trades?

A strategy that backtests perfectly but loses money in production has failed. A theory that predicts market behavior with beautiful mathematical consistency but whose predictions are empirically violated is wrong. An intuition that feels compelling but produces negative P&L over 500 live trades is not edge — it is bias.

This is the falsification criterion for trading: **live trading P&L over statistically significant sample is the only test**. Past performance does not guarantee future results, but sustained edge in live markets is the only proof that matters. Everything else — backtests, theories, intuitions, structural arguments — is hypothesis. Markets are the experiment.

This does not mean all trading knowledge is equally uncertain. Structural explanations of observed edge are stronger than empirical observations without mechanistic grounding. Validated backtests over long, varied historical periods are stronger than recent results. But none of these substitutes for live performance.

---

## How the five modes interact

The best traders integrate all five:
- **Empirical** provides the evidence base: what has historically worked
- **Statistical** quantifies confidence and expectancy: how much to believe and bet
- **Structural** explains the mechanism: why it works and how durable it is
- **Experiential** provides the speed: pattern recognition that operates faster than explicit reasoning under live market conditions
- **Theoretical** provides the framework: what the market should do and where to look for deviation

A trader operating in only one mode is systematically limited: pure empiricism without structure cannot distinguish genuine edge from data artifacts; pure theory without empiricism produces correct reasoning about wrong models; pure experience without statistical discipline cannot know whether intuitions are edge or bias; pure structure without empiricism cannot know whether the mechanism is still operating; pure statistics without experience cannot identify what to test.
