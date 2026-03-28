---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: pipeline
---

# Research-Pipeline — L6 Trading Primitive

## Primitive
The systematic process from signal identification through strategy validation to implementation; the organizational infrastructure that converts research insights into deployed trading strategies.

## Role
The research pipeline is how a trading organization systematically creates and renews its edge. Without a pipeline, strategy development is ad hoc and unscalable. With a disciplined pipeline — hypothesis generation, data collection, signal research, backtesting, paper trading, live deployment — the organization can maintain a portfolio of strategies, continuously adding new ones and retiring those that have decayed. The pipeline ensures that every strategy reaching live trading has passed defined validation gates rather than being deployed on intuition.

## Properties
- **Stage gates** — each stage has defined criteria that must be met before advancing; not all ideas reach deployment
- **Hypothesis-first** — a structural hypothesis must precede signal development; pure data mining without a hypothesis produces overfitted results
- **Validation sequence** — in-sample backtest → out-of-sample validation → paper trading → small live deployment → scale up
- **Alpha decay monitoring** — deployed strategies are continuously monitored for performance degradation; declining Sharpe triggers review
- **Portfolio of strategies** — the pipeline maintains multiple strategies at different lifecycle stages; the portfolio is more robust than any single strategy

## Behavior
```
Given: a research team, data infrastructure, and backtesting capabilities
Apply: ideation → hypothesis formation → data collection → signal research → backtesting → OOS validation → paper trade → small live → scale
       each stage has pass/fail criteria; failed strategies are documented and shelved, not deployed
Yield: a portfolio of validated, deployed strategies with ongoing monitoring; continuous pipeline of new candidates
```

## Interactions
- **signal** — the pipeline begins with signal identification; all research is signal research
- **backtesting-system** — the primary validation tool in the pipeline's middle stages
- **systematic** — systematic strategies are defined precisely enough to run through the pipeline
- **performance-attribution** — pipeline monitoring uses attribution to identify what is and is not working

## Failure Modes
- **Pipeline bypass** — deploying a strategy without running it through the full validation sequence; usually ends in live-trading failure
- **Hypothesis vacuum** — running pure data mining without structural hypotheses; produces strategies that fit historical data with no predictive validity
- **Stage gate relaxation** — lowering the bar at validation gates because the team is excited about a new strategy; overfit strategies reach live trading
- **Monitoring neglect** — deploying strategies and not monitoring them; alpha decay goes undetected until losses accumulate

## Composes Into
- **systematic** — systematic strategies require a research pipeline for development and maintenance
- **edge** — the pipeline is the organizational mechanism for creating and renewing edge
- **performance-attribution** — live strategy monitoring is a continuous attribution exercise

## uncode.it Analog
**pipeline** — The research pipeline is a data processing pipeline applied to trading ideas: raw hypothesis → data ingestion → signal computation → validation → deployment. Each stage transforms its input (the research artifact) and passes it to the next stage only if it meets quality criteria. Just as a data pipeline drops records that fail validation before they reach the output, a research pipeline drops strategies that fail validation before they reach live trading.
