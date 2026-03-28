---
reviewed: 2026-03-28
level: L7
type: microstructure
uncode_analog: err
---

# Information-Asymmetry — L7 Trading Primitive

## Primitive
The condition in which some market participants have more relevant information than others; the fundamental driver of trade, price discovery, and the market maker's adverse selection risk.

## Role
Information asymmetry is the reason markets exist. If all participants knew the same things, prices would always reflect fair value and no one would have reason to trade (except for liquidity needs). The fact that information is unevenly distributed — some participants are better informed about company prospects, economic conditions, or supply and demand — is what drives trading. When an informed participant trades, they move price toward the true value they know, which is price discovery. The market maker's core challenge is distinguishing informed from uninformed flow and pricing the asymmetry.

## Properties
- **Source diversity** — information advantage comes from many sources: private research, proprietary data, faster information processing, insider information (illegal in equities), structural position
- **Legality boundary** — in regulated markets, trading on material non-public information (MNPI) is illegal; legal information advantage comes from better research and faster analysis of public information
- **Decay rate** — information asymmetry is temporary; once the informed trader acts, the price moves, revealing the information to all; the advantage shrinks with each trade
- **Adverse selection** — the risk that a market maker takes the other side of an informed trade; they sell to someone who knows the asset will rise, or buy from someone who knows it will fall
- **Glosten-Milgrom model** — the foundational microstructure model: market makers widen spreads to compensate for the expected cost of trading with informed participants

## Behavior
```
Given: a market with participants who have different information about an asset's value
Apply: informed participants trade in the direction their information supports
       uninformed participants trade for liquidity or risk management reasons
Yield: price moves toward the informed participant's private value estimate
       market makers lose to informed flow, gain from uninformed flow; spread calibrated to net zero
```

## Interactions
- **order-flow** — information asymmetry is expressed through order flow; informed trades are the mechanism of information revelation
- **price-discovery** — information asymmetry is what makes price discovery valuable; without it, there is nothing to discover
- **signal** — a trading signal is a legal form of information advantage: better analysis of public data
- **edge** — edge often comes from information advantages: better data, faster processing, structural position

## Failure Modes
- **Legal boundary violation** — trading on MNPI; the highest form of information advantage, strictly illegal in equity markets
- **Adverse selection accumulation** — a market maker or strategy that consistently trades with informed participants without recognizing the pattern
- **Information asymmetry exhaustion** — continuing to trade a signal after the information advantage has been competed away; now trading on symmetric information
- **False information advantage** — believing you have an information advantage that you do not; overconfidence in proprietary analysis that others have reached the same conclusions about

## Composes Into
- **price-discovery** — information asymmetry is the engine of price discovery
- **market-efficiency** — market efficiency theory addresses how quickly information asymmetry is eliminated through price discovery
- **signal** — signals are systematized information advantages; they convert information asymmetry into tradeable edges

## uncode.it Analog
**Err** — Information asymmetry is the Err state for uninformed market participants: they are operating with incomplete information, and their decisions will systematically produce worse outcomes than participants with the full information set. Just as a computation operating on incorrect input produces wrong output (Err), a trader operating with less information than the counterparty is systematically disadvantaged in every trade. The spread is the price of operating in this Err state.
