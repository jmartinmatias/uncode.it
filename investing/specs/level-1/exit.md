---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: result
---

# Exit — L1 Investing Primitive

## Primitive
Sell a position because the investment thesis is complete, broken, or a significantly better capital allocation opportunity exists; crystallizes the investment outcome with explicit decision logic.

## Role
Exit is `sell` with decision logic attached. The sell operation is mechanical — exchange asset for cash. Exit is the judgment about when sell is appropriate. There are exactly three valid reasons to exit an investment: (1) the thesis is complete — price has reached or exceeded intrinsic value; (2) the thesis is broken — the reason you bought no longer holds; (3) a clearly superior opportunity exists that justifies the friction and tax cost of exit. All other reasons to exit — "it's down a lot," "everyone is selling," "I need to lock in gains" — are thesis-blind and typically produce bad outcomes.

## Properties
- **Thesis-driven trigger** — exit is triggered by thesis logic, not price movement
- **Three-condition structure** — thesis complete, thesis broken, better alternative; any valid exit fits one of these
- **Friction acknowledgment** — exit has real costs: bid-ask spread, taxes on gains, loss of position in illiquid asset; must exceed these frictions to be justified
- **Symmetry with entry** — the reason for exit should be the logical complement of the reason for entry; if you bought because it was cheap, you sell when it is no longer cheap
- **Pre-commitment value** — writing exit conditions at time of purchase prevents emotional exit decisions later; pre-commitment is the investor's most powerful decision tool
- **Partial exit option** — exit need not be complete; reducing a position is an option when conviction has partially decreased or a partial opportunity exists

## Behavior
```
Given: a position with a documented thesis and current market price
Apply: evaluate thesis completeness, thesis integrity, and availability of superior alternatives
Yield: exit decision (full, partial, or hold) with documented reasoning referencing the original thesis
```

## Interactions
- **thesis** — exit is triggered by changes in thesis status: complete or broken
- **sell** — the operation that implements the exit decision
- **return** — exit crystallizes the return; the holding period return is locked in at exit
- **capital** — exit returns capital for redeployment
- **thesis-monitoring** — the system that tracks whether exit conditions have been reached

## Failure Modes
- **Price-triggered exit** — selling because price is down without examining thesis integrity; classic panic selling
- **Profit-taking exit** — selling because price is up without checking whether thesis is complete; exits great compounders too early
- **No exit plan** — buying without documenting exit conditions; subsequent exit decisions are made emotionally
- **Exit to activity** — exiting a good investment to redeploy into something less certain; trading known quality for unknown quality

## Composes Into
- **sell** — the operation exit triggers
- **portfolio-management** — exits are a component of ongoing portfolio management
- **thesis-monitoring** — the system that identifies when exit conditions are met
- **tax-management** — exit timing affects tax outcomes significantly

## uncode.it Analog
**result** — Exit is `result`: it crystallizes the investment computation into its final value. Like `result` that ends a computation and returns either `Ok(value)` or `Err(reason)`, exit ends the investment period and returns either a gain (thesis completed successfully) or a loss (thesis failed). The decision about when to call `result` — when to end the computation — is the investor's most consequential judgment.
