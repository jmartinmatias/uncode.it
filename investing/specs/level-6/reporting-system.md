---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: logger
---

# Reporting System — L6 Investing Primitive

## Primitive
The accurate, timely tracking of performance, positions, cost bases, tax lots, and benchmark comparisons; the information infrastructure without which portfolio management, attribution, and tax optimization cannot function.

## Role
The reporting system is the investor's nervous system: it converts raw market data and transaction records into the information needed to make portfolio decisions, measure performance, optimize taxes, and fulfill reporting obligations. Without accurate, up-to-date records of cost basis, holding period, position sizes, and benchmark returns, every other system operates on incomplete information. The investor who doesn't know exactly what they own, what they paid for it, and how it has performed cannot manage the portfolio rationally.

## Properties
- **Accuracy** — cost basis, tax lot, and transaction records must be accurate to enable tax management and performance measurement
- **Timeliness** — positions and values must be current; stale data leads to decisions based on wrong information
- **Tax lot granularity** — each purchase is a separate tax lot with its own basis and holding period; reporting must track at this level
- **Benchmark integration** — performance must be automatically compared against benchmark; manual calculations are error-prone
- **Consolidated view** — aggregates all accounts (taxable, IRA, 401k, HSA) into a single portfolio view; single-account views are incomplete
- **Audit trail** — all transactions are recorded with timestamps and rationale; the audit trail enables post-mortem and tax documentation

## Behavior
```
Given: all portfolio transactions, current market prices, and benchmark returns
Apply: aggregate into accurate position records with cost basis, holding period, unrealized gain/loss, and benchmark comparison
Yield: a real-time, consolidated portfolio view enabling performance attribution, tax management, and compliance reporting
```

## Interactions
- **performance-attribution** — reporting provides the raw data attribution uses
- **tax-management** — accurate tax lot data is the foundation of tax management
- **portfolio-management** — reporting provides the information portfolio management needs to operate
- **benchmark** — reporting system integrates benchmark return data for continuous comparison

## Failure Modes
- **Cost basis errors** — incorrect cost basis leads to wrong gain/loss calculations and potential tax compliance issues
- **Account aggregation gaps** — reporting on some accounts while missing others; decisions made on partial information
- **Manual record-keeping** — relying on spreadsheets that are not updated in real-time; data integrity degrades over time
- **Benchmark mismatch** — comparing performance against the wrong benchmark; incorrect benchmarks generate misleading performance assessments

## Composes Into
- **portfolio-management** — reporting is the information layer for portfolio management
- **tax-management** — tax lot reporting is essential for tax management
- **performance-attribution** — reporting data is the input for attribution

## uncode.it Analog
**logger** — The reporting system is a `logger` for the investment process: it records all transactions, states, and outcomes with timestamps and detail sufficient for audit and analysis. Like a structured logger that captures events in a queryable format, the reporting system captures all portfolio events (transactions, valuations, dividends) in a structure that enables performance analysis, tax reporting, and decision review.
