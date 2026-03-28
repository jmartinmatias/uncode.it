---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: identity
---

# Asset — L0 Investing Primitive

## Primitive
A resource with economic value that produces future cash flows or appreciation, independent of what anyone is currently willing to pay for it.

## Role
The asset is the object of all investing activity. Before any valuation, allocation, or strategy, the investor must identify what they are actually buying — not a ticker symbol, but an underlying economic reality with cash flow characteristics. Assets are not interchangeable: a bond with fixed coupons, a business with growing earnings, and a piece of land with rental potential have fundamentally different natures. Getting the nature of the asset right is prerequisite to every subsequent operation.

## Properties
- **Cash flow profile** — the pattern of future economic benefits: fixed (bonds), variable (equities), residual (real estate equity), or appreciation-dependent (growth stocks)
- **Durability** — how long the asset continues to produce value; infinite for going-concern businesses, finite for depleting resources
- **Transferability** — the ease with which ownership can be passed to another party
- **Divisibility** — whether the asset can be broken into smaller units without losing value
- **Counterparty exposure** — whether the asset's value depends on another party's ability to perform (bonds yes, gold no)
- **Inflation sensitivity** — whether cash flows grow with inflation (some equities, real assets) or are fixed in nominal terms (bonds)

## Behavior
```
Given: a resource claimed to have economic value
Apply: identification of the underlying cash flow or appreciation mechanism
Yield: an asset with a defined nature, cash flow profile, and durability
```

## Interactions
- **price** — what the market charges for the asset today; may differ substantially from intrinsic worth
- **value** — the present value of the asset's future cash flows; the anchor for all valuation work
- **yield** — the current income the asset produces as a fraction of its price
- **liquidity** — how quickly the asset can be converted to cash without significant loss
- **asset-class** — the category to which the asset belongs; determines its expected behavior

## Failure Modes
- **Mistaking speculation for assets** — buying something with no cash flows (pure commodity, meme token) and treating it as an investment
- **Counterparty blindness** — ignoring that a "bond" is only as good as the issuer's ability to pay
- **Asset identity confusion** — treating a highly leveraged company's equity as equivalent to an unlevered one; the capital structure changes the risk profile of the asset
- **Obsolescence blindness** — failing to see that the asset's cash flow mechanism is being disrupted (Kodak film assets, taxi medallions)

## Composes Into
- **position** — a specific holding in this asset with a defined cost basis
- **portfolio** — the collection of all assets held
- **asset-class** — the category this asset belongs to
- **valuation** — the systematic estimate of this asset's intrinsic worth

## uncode.it Analog
**identity** — An asset is identity applied to economic reality: the thing as it is before any valuation, transformation, or composition. Just as `identity` returns its argument unchanged, the asset primitive asks us to see the economic object for what it is before any analysis is applied.
