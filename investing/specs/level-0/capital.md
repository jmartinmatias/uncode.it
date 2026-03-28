---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: resource
---

# Capital — L0 Investing Primitive

## Primitive
The financial resources available for allocation; the finite constraint that must be preserved through compounding to build wealth across time.

## Role
Capital is the investor's raw material and their constraint. Unlike the trader who can lever capital many times over, the long-horizon investor treats capital as something to be carefully stewarded — deployed where risk-adjusted returns are highest, preserved from permanent loss, and allowed to compound without interruption. Capital has an opportunity cost: every dollar deployed into one asset is a dollar unavailable for another. This makes every allocation decision a comparison, not just an evaluation.

## Properties
- **Finiteness** — capital is bounded; it cannot be replaced if permanently lost through poor allocation
- **Opportunity cost** — idle capital has a cost (foregone returns); deployed capital has a cost (the next best alternative foregone)
- **After-tax nature** — what actually compounds is after-tax capital; pre-tax returns overstate the compounding base
- **Permanence spectrum** — permanent capital (endowments, Berkshire float) enables truly long-horizon investing; temporary capital (subject to withdrawal) forces shorter thinking
- **Purchasing power** — capital must grow faster than inflation to preserve real wealth; nominal capital growth can mask real capital destruction
- **Stewardship dimension** — long-horizon capital often represents obligations to future claimants (heirs, pensioners, beneficiaries)

## Behavior
```
Given: a finite pool of financial resources with a defined time horizon and obligation structure
Apply: allocation across assets according to a portfolio construction process
Yield: capital deployed in positions with expected returns, risks, and time horizons
```

## Interactions
- **allocate** — the operation that distributes capital across assets
- **size** — determines how much capital goes to each position
- **return** — capital earns return; return grows capital
- **risk** — risk can permanently destroy capital; preservation is prerequisite for compounding
- **compounding** — capital reinvested earns return on return; this is how capital grows exponentially

## Failure Modes
- **Permanent loss** — capital destroyed through bad allocation cannot be recovered; the asymmetry of loss makes preservation paramount
- **Inflation erosion** — capital not growing at least as fast as inflation is shrinking in real terms
- **Forced liquidation** — capital that must be withdrawn at the wrong moment (margin calls, redemptions, personal emergencies) converts temporary price declines into permanent losses
- **Cash drag** — excessive idle capital earns nothing while deployment opportunities exist
- **Over-leverage** — borrowed capital amplifies both returns and losses; permanent loss at the leveraged level can wipe equity entirely

## Composes Into
- **portfolio** — the current deployed state of all capital
- **position** — individual capital allocations to specific assets
- **stewardship** — the philosophy of holding capital in trust
- **compounding** — the mechanism by which capital grows over time

## uncode.it Analog
**resource** — Capital is the `resource` primitive: finite, must be explicitly allocated, and exhausted if not managed carefully. Like computational resources (memory, threads, connections), capital can be over-allocated (leverage), under-utilized (cash drag), or permanently consumed (permanent loss). Resource management in both domains requires tracking what is available, what is deployed, and what the cost of each allocation is.
