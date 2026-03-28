---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: pattern-match
---

# Special Situations — L3 Investing Primitive

## Primitive
Invest in assets undergoing specific corporate events — spin-offs, mergers, restructurings, bankruptcies, rights offerings — where the event itself creates a temporary price dislocation from intrinsic value that resolves as the event completes.

## Role
Special situations investing was Joel Greenblatt's insight in "You Can Be a Stock Market Genius": certain corporate events predictably cause institutional investors to sell regardless of price, creating temporary mispricings that patient, analytical investors can exploit. A spin-off that lands in the wrong index fund forces index funds to sell immediately; the resulting price depression is not fundamental but mechanical. The special situations investor understands what the event is doing to the security's ownership structure and capitalizes on the predictable selling.

## Properties
- **Event-driven thesis** — the return catalyst is the event's resolution, not general business improvement; the thesis has a defined endpoint
- **Mechanistic selling** — many special situation mispricings arise because certain investors (index funds, income-only mandates) must sell regardless of price
- **Time-bounded** — special situations resolve within months to a few years; the holding period is tied to the event timeline
- **Complexity premium** — special situations are complex (understand the spin-off mechanics, the bankruptcy claim structure, the merger arbitrage terms); complexity deters most investors and creates opportunity for those who do the work
- **Event risk** — the event may not complete as expected; mergers break, restructurings stall, bankruptcies produce lower-than-expected recoveries
- **Correlation reduction** — special situations returns are driven by idiosyncratic events rather than market direction; they can provide genuine diversification

## Behavior
```
Given: a corporate event creating a security that is forced to be sold by certain investor classes
Apply: analyze the post-event security's intrinsic value independent of the mechanical selling pressure; buy at the depressed price
Yield: a return driven by the resolution of the temporary dislocation as price converges to intrinsic value
```

## Interactions
- **thesis** — special situations thesis is event-specific; the catalyst and resolution timeline are explicit
- **exit** — exit is defined by event resolution, not price level
- **margin-of-safety** — the dislocation from intrinsic value is the margin of safety in special situations
- **fundamental-analysis** — required to estimate intrinsic value of the post-event security

## Failure Modes
- **Event non-completion** — merger gets blocked by regulators; the spread was not a free lunch
- **Complexity overconfidence** — understanding the mechanics of the event without understanding the underlying business value
- **Event crowding** — popular special situations become crowded trades; the spread compresses before resolution
- **Liquidity trap** — post-reorganization securities and spin-offs can be illiquid; exiting at the modeled price may be impossible

## Composes Into
- **due-diligence** — special situations require deep event-specific due diligence
- **value-investing** — special situations is a subset of value investing focused on event-driven catalysts
- **research-process** — special situations require a specialized research process

## uncode.it Analog
**pattern-match** — Special situations investing is `pattern-match` applied to corporate events: the investor matches the event type (spin-off, merger, bankruptcy, rights offering) to a playbook of known behavior and expected returns. Like `match(event) { SpinOff => apply_spinoff_playbook(); Merger => analyze_spread(); Bankruptcy => map_claim_structure(); }`, each event type triggers a specific analytical framework.
