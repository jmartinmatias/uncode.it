# How to Build a Portfolio

> Solved with `pipe(allocation, diversification, compounding, rebalance, cost, tax, horizon)`

You are starting from cash and building a long-term equity portfolio designed to grow over decades.

---

## Step 1: allocation — Decide the capital structure before picking anything

Allocation is the highest-leverage decision in portfolio construction. Studies consistently show that asset allocation explains more than 90% of long-term return variance. Decide your split between equities, bonds, and cash before you consider any individual security. The allocation encodes your risk tolerance, not your market views.

```
allocation(total_capital=100%) →
  {
    equities: 80%,   // long-term growth engine
    bonds: 15%,      // volatility dampener and dry powder source
    cash: 5%         // optionality for opportunities
  }
```

---

## Step 2: diversification — Split capital to reduce concentration risk

Within equities, diversification is not about owning many things — it is about owning uncorrelated things. Two hundred tech stocks are not diversified. Ten positions across different geographies, industries, and business models may be. The goal is to ensure that no single failure is fatal to the portfolio.

```
diversification(equities_allocation) →
  split(capital, [
    us_large_cap(30%),
    international_developed(20%),
    emerging_markets(15%),
    small_cap(10%),
    sector_tilts(5%)
  ])
  → no_single_position > 10%
  → no_single_sector > 25%
```

---

## Step 3: compounding — Design for time, not for performance

Compounding is not a strategy — it is the mechanism by which patience creates wealth. The portfolio structure must protect compounding: avoid large drawdowns, minimize forced selling, reinvest dividends automatically. A portfolio that earns 12% and loses 30% every few years compounds far worse than one that earns 9% consistently.

```
compounding(portfolio, time=30_years) →
  loop(
    each_year: {
      reinvest(dividends),
      avoid(forced_liquidation),
      resist(performance_chasing)
    }
  )
  → $100K at 9% for 30 years = $1.33M
  → $100K at 12% with -30% every 5 years = $890K
```

---

## Step 4: rebalance — Restore the intended allocation systematically

Markets drift. Over time, winners grow to dominate the portfolio, concentrating risk in whatever has performed best recently — exactly the wrong moment to be concentrated. Rebalancing is the mechanical act of selling what has grown too large and buying what has fallen behind, restoring your intended risk profile.

```
rebalance(portfolio, target_allocation, trigger=threshold(5%)) →
  check(each_position_vs_target) →
  if drift > 5%:
    sell(overweight) → buy(underweight)
    → restore(target_allocation)
  → schedule(annual_review)
```

---

## Step 5: cost — Treat every fee as a return you are permanently giving away

Costs are the only certain negative return in investing. A 1% annual management fee sounds small; over 30 years, it consumes roughly 26% of your ending wealth. Minimize costs everywhere: prefer low-expense-ratio index funds, avoid unnecessary trading, choose tax-advantaged accounts. Cost reduction is the highest-certainty alpha available to any investor.

```
cost(portfolio) →
  audit([expense_ratios, trading_costs, advisory_fees, platform_fees]) →
  target: total_cost < 0.20% annually
  → eliminate(active_funds_above_0.5%)
  → prefer(ETFs, index_funds)
```

---

## Step 6: tax — Optimize the after-tax return, not the pre-tax return

Tax is a cost with structure you can influence. Hold positions longer than one year to access long-term capital gains rates. Use tax-loss harvesting to offset gains. Locate tax-inefficient assets (bonds, REITs) in tax-advantaged accounts and growth assets in taxable accounts. The investor who ignores tax structure pays a silent partner who contributes nothing.

```
tax(portfolio) →
  locate(
    tax_advantaged_accounts ← [bonds, REITs, high_turnover_funds],
    taxable_accounts ← [buy_and_hold_equities, index_ETFs]
  )
  → harvest_losses(when_available)
  → hold > 12_months(for_LTCG_rate)
```

---

## Step 7: horizon — Let the time horizon determine everything else

The portfolio structure that is correct for a 5-year horizon is catastrophically wrong for a 30-year horizon. Longer horizons tolerate higher equity allocations, higher volatility, and lower liquidity. The investor who treats a 30-year portfolio like a 3-year one destroys the advantage that time provides.

```
horizon(investor, years=30) →
  if horizon > 20_years:
    → equities(80-100%)
    → bonds(0-20%)
    → cash(minimal)
    → rebalance(annually, not reactively)
  if horizon < 5_years:
    → reduce_equities
    → increase_bonds_and_cash
```

---

A portfolio is a system, not a collection. Allocation sets the structure, diversification limits catastrophe, compounding rewards patience, rebalancing enforces discipline, cost reduction guarantees a margin, tax optimization keeps more of what you earn, and horizon aligns the whole system with its actual purpose. The investor who gets these seven primitives right does not need to be clever about individual securities — the system does the work.
