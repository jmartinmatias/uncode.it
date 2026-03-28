# Trading Ontology — What Kinds of Things Exist in Trading

Trading involves five distinct ontological categories. Every concept in a market belongs to one or more of them. Understanding which category something belongs to determines how you can reason about it.

---

## 1. Market

The environment in which trading occurs. Markets are not passive backdrops — they are active systems that aggregate information, set prices, and create the conditions under which edge either exists or does not.

**What it contains:** price, volume, liquidity, volatility, spread, order flow, bid-ask dynamics, price discovery, dark pools, auction mechanisms, market microstructure — any property of the market environment as distinct from the trader's position within it.

**Why it matters:** Markets determine what is possible. A market with no liquidity cannot be traded without severe impact. A market with no volatility offers no opportunity. A market with high information asymmetry punishes uninformed participants. The market is the constraint system within which all trading occurs.

**How it behaves:** Markets are reflexive — participant actions change the market, which changes the conditions for future actions. They are non-stationary: statistical properties that held last year may not hold today. They are adversarial: when you buy, someone sells; their interests are opposed to yours; at least one of you is wrong.

**Examples by level:**
- L0: price, volume, spread, liquidity, volatility — pure market properties
- L7: price-discovery, order-flow, market-impact, bid-ask-dynamics — microstructure of how markets function
- L8: algorithmic-revolution, passive-rise — how markets evolve over time

---

## 2. Position

What the trader holds and its properties. A position is the current state of the trader's market exposure — the accumulated result of prior operations.

**What it contains:** position (direction and size), exposure (aggregate risk), P&L (realized and unrealized), drawdown (accumulated adversity), alpha (return above benchmark), book (the complete set of positions), portfolio (positions with their correlations).

**Why it matters:** Position is the trader's current state. Every decision in trading changes position state or manages existing position state. Risk is measured as a function of position. P&L is the accumulated consequence of position changes over time. Without understanding current position, no intelligent trading decision is possible.

**How it behaves:** Positions have direction (long or short), magnitude (size), duration (how long held), and cost basis (at what price entered). They accumulate P&L continuously as market prices move. They have risk properties: maximum loss potential, correlation to other positions, exposure to specific factors.

**Examples by level:**
- L0: position, capital — the state being managed
- L2: book, portfolio, P&L, drawdown, exposure — structures that emerge from managing multiple positions
- L4: position-management — the ongoing process of adjusting live positions

---

## 3. Process

The ordered sequence of decisions and actions that constitute trading. A trading process is a function: given specific market conditions and position state, it reliably produces specific decisions.

**What it contains:** signal → setup → entry → position management → exit. Also: the research pipeline that produces strategies, the backtesting system that validates them, the review process that improves them.

**Why it matters:** Trading without process is gambling. Process converts signal into decision, decision into order, order into position, position management into outcome, and outcome into learning. The quality of process is what separates trading from speculation — and what makes improvement possible.

**How it behaves:** Trading processes have preconditions (a signal present, a setup met, risk capacity available), steps (entry criteria evaluation, sizing, order routing, execution), management phases (monitoring, scaling, hedging), and terminal states (exit criteria met, stop triggered, thesis broken). They can fail at any step. Good process produces better outcomes over large samples even when individual trades lose.

**Examples by level:**
- L1: buy, sell, enter, exit, execute — the atomic process steps
- L3: trend-following, mean-reversion, arbitrage — processes with defined contracts
- L4: setup, entry-criteria, exit-criteria — pattern-level process specifications
- L6: execution-system, research-pipeline — systems that make process executable at scale

---

## 4. Risk

The quantification and management of adverse outcomes. In trading, risk is not optional — it is the cost of having a position at all. The question is never whether to take risk, but how much, of what kind, and in exchange for what expected return.

**What it contains:** risk (probability × magnitude of adverse outcome), volatility (uncertainty made measurable), drawdown (accumulated adverse outcomes), stop (the automated risk control), hedge (the offsetting position), exposure (aggregate risk), risk-management pattern, risk-system.

**Why it matters:** Risk is the other side of every return. A trade with no risk has no return (arbitrage approaches this but never reaches it). A trade with unbounded risk can produce ruin regardless of win rate. Risk management is not defensive pessimism — it is the prerequisite for survival long enough to let edge compound.

**How it behaves:** Risk has two dimensions: probability (how likely is an adverse outcome?) and magnitude (how bad is it if it happens?). Both must be managed. A 1% chance of losing 100% of capital is more dangerous than a 50% chance of losing 1%. Risk compounds in adverse directions — a 50% drawdown requires a 100% gain to recover. This asymmetry is the central fact of risk management.

**Examples by level:**
- L0: risk, volatility — the fundamental uncertainty primitives
- L1: stop, hedge — the operational risk controls
- L4: risk-management, thesis-break — the pattern-level risk decisions
- L9: risk-first — the philosophy that survival precedes profit

---

## 5. Information

What is known, when it is known, and who knows it first. In efficient markets, the value of information is determined by its exclusivity and timeliness — public information is already in the price.

**What it contains:** signal (information with predictive value), edge (the systematic advantage derived from better information or better processing of public information), thesis (the specific belief about why a trade should be profitable), information-asymmetry (some participants know more than others), price-discovery (the process by which information is incorporated into price).

**Why it matters:** All trading is, at its core, a competition over information. A price moves because someone with more information acts, which reveals that information to everyone else. Signal degrades when too many actors trade on it. Edge is the sustainable translation of better information or better processing into consistent positive expectancy. The moment a signal is fully public, it stops being a signal.

**How it behaves:** Information has a lifecycle: private → acted upon → partially revealed → public → in the price. The value of information decreases monotonically as it moves through this cycle. Structural information advantages (faster data, better models, regulatory expertise) are more durable than content advantages (specific facts that become stale). Edge derived from information must be continuously renewed as markets adapt.

**Examples by level:**
- L0: signal, edge — the pure information primitives
- L2: thesis, alpha — information crystallized into a trading belief and its verification
- L7: information-asymmetry, order-flow — microstructure of how information flows through markets
- L9: market-as-teacher — the philosophy that market P&L is the only truthful information about a thesis

---

## Ontological intersections

Some primitives span categories:

- **signal** is Information (data with predictive value) and Market (it is derived from market behavior and degrades when market participants adapt to it)
- **volatility** is Market (a property of price movement) and Risk (the primary measure of uncertainty in position value)
- **thesis** is Information (the specific belief driving a trade) and Process (it determines entry, management, and exit decisions)
- **edge** is Information (better knowledge or processing) and Process (it must be embedded in a systematic process to be realized)
- **drawdown** is Position (accumulated P&L decline) and Risk (a measure of strategy health and psychological pressure)

These intersections are not anomalies — they reveal the density of the primitive. The most powerful trading concepts operate simultaneously in multiple ontological categories.
