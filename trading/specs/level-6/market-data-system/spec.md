---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: stream
---

# Market-Data-System — L6 Trading Primitive

## Primitive
The infrastructure for ingesting, normalizing, storing, and distributing real-time and historical price, volume, and order book data across the trading organization.

## Role
Market data is the raw material of all trading decisions. Without accurate, timely data, signals cannot be computed, risks cannot be measured, and positions cannot be priced. The market data system is the foundational infrastructure layer: it connects to exchanges and data vendors, normalizes data across different formats and conventions, handles gaps and errors, stores historical data for backtesting, and distributes real-time data to all consuming systems. Data quality is a competitive advantage; data errors are a source of catastrophic losses.

## Properties
- **Latency** — real-time data must arrive at consuming systems as fast as possible; every microsecond of data latency is a potential competitive disadvantage
- **Completeness** — missing ticks are missing information; the system must detect and handle gaps
- **Normalization** — data from different exchanges uses different formats, ticker symbols, and conventions; normalization makes it all consistent
- **Historical depth** — backtesting requires many years of clean historical data; point-in-time data that reflects what was known at each moment
- **Alternative data** — beyond price and volume: earnings transcripts, satellite imagery, credit card transaction data; increasingly part of the data ecosystem

## Behavior
```
Given: raw market data feeds from exchanges, data vendors, and alternative data sources
Apply: ingest → normalize → validate (detect errors and gaps) → store → distribute to consumers
       real-time path: sub-millisecond delivery to strategy and risk systems
       historical path: clean storage accessible for research and backtesting
Yield: reliable, consistent, low-latency data available to all systems; historical archive for research
```

## Interactions
- **signal** — signals are computed from market data; data quality determines signal quality
- **backtesting-system** — historical market data is the primary input to the backtesting system
- **risk-system** — real-time market data enables real-time position pricing and risk calculation
- **execution-system** — real-time quotes are consumed by the execution system for smart order routing

## Failure Modes
- **Data feed outage** — exchange connection fails; the system operates on stale data; positions are mispriced
- **Stale tick** — a price that has not updated but appears to be real-time; strategy consumes the stale price and trades incorrectly
- **Ticker symbol change** — a company changes its ticker; data joins across time fail; historical analysis is broken
- **Point-in-time violation** — historical database stores revised data rather than originally reported data; backtests use information not available at the time

## Composes Into
- **backtesting-system** — the historical market data layer
- **research-pipeline** — research begins with data; data quality determines research quality
- **execution-system** — real-time market data enables smart order routing

## uncode.it Analog
**stream** — The market data system is the stream infrastructure: it provides a continuous, reliable flow of data from sources (exchanges, vendors) to consumers (strategy, risk, execution systems). Just as a data stream abstraction handles buffering, backpressure, error handling, and consumer subscription, the market data system handles the complexity of connecting to many data sources, managing their different protocols, and delivering a clean, consistent stream to all downstream consumers.
