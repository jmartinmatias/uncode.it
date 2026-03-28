---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: route
---

# Transfer — L1 Brewing Primitive

## Primitive
Move beer from one vessel to another, separating it from yeast sediment, trub, or other solids; a separation operation with the critical constraint of oxygen exclusion.

## Role
Transferring beer is unavoidable — at minimum, beer moves from fermenter to packaging vessel. Transfers are separation operations: the goal is to move the clear beer while leaving behind the yeast cake, trub, and other sediment. But every transfer is an oxygen risk. Lines, fittings, and receiving vessels must be purged with CO2 to prevent oxygen pickup. Transferring to a secondary fermenter after primary is optional and style-dependent — it was historically common practice but modern brewing often bypasses secondary, instead leaving beer on primary yeast for conditioning. When it occurs, transfer should be executed with minimum oxygen exposure and minimum agitation.

## Properties
- **Gravity transfer** — beer flows by height differential; gentle; low oxygen risk if lines are purged
- **Pump transfer** — active pumping; risk of aeration if not properly sealed
- **CO2 purging** — receiving vessel purged with CO2 before transfer; critical for oxygen-sensitive styles
- **Autosiphon** — manual transfer device for homebrew; careful technique required
- **Sediment threshold** — how much yeast/trub is acceptable in transferred beer; depends on style and next step

## Behavior
```
Given: fermenting or conditioned beer above yeast sediment/trub layer
Apply: transfer via siphon or pump through closed-system tubing into purged receiving vessel
Yield: beer separated from bulk of yeast and trub; oxygen exposure minimized;
       cleaner substrate for conditioning or packaging
```

## Interactions
- **oxygen** — every transfer is an oxygen exposure opportunity; must be minimized with CO2 purging
- **ferment** — transfer typically follows primary fermentation completion
- **condition** — secondary vessel is often the conditioning vessel
- **CO2** — used to purge receiving vessel and lines before transfer

## Failure Modes
- **Oxygen pickup** — oxidized beer; detectable staleness; common error, hard to correct
- **Yeast carryover** — excessive sediment transferred; continued refermentation where not desired
- **Aeration via splash** — beer splashing into receiving vessel introduces oxygen
- **Contamination from lines** — improperly sanitized transfer equipment; infection

## Composes Into
- **condition** — transfer to conditioning vessel is prerequisite to conditioning
- **package** — the final transfer into the finished packaging vessel
- **quality-control** — oxygen measurement at transfer is a key quality metric in commercial brewing

## uncode.it Analog
**route** — Transfer is `route`: it routes beer from one vessel to the next in the production pipeline, directing the stream from its current location to its required destination — fermenter to conditioning tank, conditioning tank to bright beer tank, bright beer tank to packaging. Like `route` which directs a message or request to its intended handler without transforming its content, transfer moves beer to where the next operation needs it.
