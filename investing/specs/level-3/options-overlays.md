---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: wrap
---

# Options Overlays — L3 Investing Primitive

## Primitive
Use options contracts on existing positions to generate additional income (covered calls) or reduce downside risk (protective puts) without changing the underlying long-term investment thesis.

## Role
Options overlays allow the long-term investor to enhance the return or reduce the risk of existing positions without exiting them. A covered call on a fully-valued position generates income while implicitly committing to sell at the strike price — appropriate when the investor believes the position is fairly valued. A protective put on a concentrated position insures against near-term downside while preserving the long-term holding — appropriate when the investor has high conviction in the long run but faces a specific near-term risk. The overlay does not replace the investment decision; it optimizes the economic terms.

## Properties
- **Position preservation** — overlays operate on existing positions; the long-term thesis is not disrupted
- **Premium income** — covered calls generate option premium income that supplements position return
- **Cost of protection** — protective puts cost money (the premium); this is the insurance premium for downside protection
- **Strike price judgment** — covered call strike prices above estimated fair value prevent selling at a price the investor is happy to receive; strikes below fair value give away upside unnecessarily
- **Tax complexity** — options transactions create additional tax events and can affect the tax treatment of underlying positions
- **Time-limited** — options have expiration dates; overlay strategies require active management to roll positions

## Behavior
```
Given: an existing position and a view on near-term risk or return
Apply: sell calls above fair value (generating income, accepting exit obligation) or buy puts below current price (paying insurance, limiting downside)
Yield: modified risk/return profile for the position — enhanced income via calls or limited downside via puts — without changing the underlying investment thesis
```

## Interactions
- **hedge** — protective puts implement the hedge operation using options
- **position** — overlays operate on existing positions
- **yield** — covered calls augment position yield through premium income
- **risk** — puts reduce risk by setting a floor on position losses
- **tax-efficiency** — options activity must be integrated into tax management

## Failure Modes
- **Strike price error** — selling calls with strikes below estimated fair value; the investor gives away upside they should retain
- **Expiration management failure** — letting options expire or roll without deliberate management of the position economics
- **Complexity accumulation** — managing too many overlays simultaneously; the operational complexity exceeds the incremental return benefit
- **Thesis forgetting** — an options overlay that evolves into a short-term trading strategy on top of a long-term investment; the overlay tail wagging the investment dog

## Composes Into
- **hedge** — puts implement the hedge operation
- **portfolio-management** — overlays are managed within ongoing portfolio management
- **tax-management** — options tax treatment is part of tax management

## uncode.it Analog
**wrap** — Options overlays are `wrap` applied to positions: they add a layer of behavior (income generation or downside protection) around the core investment without changing its fundamental nature. Like a `wrap` function that decorates an existing function with additional behavior (logging, error handling, caching), an overlay decorates an existing position with additional economic properties while leaving the underlying investment thesis intact.
