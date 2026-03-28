---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: partition
---

# Whirlpool — L1 Brewing Primitive

## Primitive
The centrifugal rotation of hot wort to concentrate hop material, hot break proteins, and other kettle trub into a compact cone at the center of the kettle bottom, enabling clear wort to be drawn from the outer edge; also used as a temperature-controlled hop addition stage for aroma and biotransformation.

## Role
Boiling wort is violent and imprecise. The boil produces hot break — coagulated proteins — and accumulates spent hop pellets, leaf material, and other solids. Sending this material into the chiller and fermentor produces off-flavors, foam instability, and can support bacterial growth. The whirlpool separates it.

By stirring wort in a single circular direction and allowing it to spin freely, centrifugal force drives solids outward — but because the vessel is cylindrical and the bottom creates drag, the solids actually concentrate toward the center bottom. This is the Rankine vortex: the physics that makes the whirlpool work. Clear wort can be drawn from the outer wall, well away from the trub cone.

The whirlpool has a second role that has become central in modern brewing: the **whirlpool hop addition**. Hops added to wort at 170–185°F (below boiling) contribute aroma compounds that would be driven off at boiling temperature, but the temperature is high enough for partial alpha acid isomerization. More importantly, at these temperatures certain hop compounds undergo biotransformation — enzymatic modification that produces new flavor compounds not present in the raw hop. This is a primary technique in producing the distinctive tropical and juicy character of modern IPAs.

## Properties
- **Temperature at addition** — hops added above 185°F (85°C) produce significant bitterness (isomerization active); below 170°F (77°C), isomerization nearly stops and aroma is maximized; 170–185°F is the biotransformation window where geraniol → citronellol/geranyl acetate conversion is most active with some residual isomerization
- **Stand time** — wort rests in the whirlpool for 10–30 minutes after hop addition; each minute of stand time at whirlpool temperature adds both IBU and aroma extraction; most hop schedule calculators have a separate whirlpool IBU calculator that accounts for stand temperature and time
- **Whirlpool hop rate** — modern NEIPAs and hazy pale ales use 1–3 oz/gallon of dry-equivalent whirlpool hops; the high rate produces hop creep risk (hop-borne enzymes restart fermentation); managed by full fermentation completion before dry-hopping and monitoring package pressure
- **Trub cone formation** — requires 10–15 minutes of rest after stirring stops; the Rankine vortex physics drives solids to the center-bottom; disturbing the wort after the cone forms breaks it and re-suspends the trub
- **Pump vs. paddle** — commercial breweries use a tangential inlet (pump creates centrifugal rotation by entering the kettle tangentially at the wall); homebrewers use a mash paddle or large spoon; the physics is identical; commercial systems maintain rotation indefinitely; homebrewing systems must stir and then leave the wort to spin freely
- **Pellet vs. leaf hop trub** — pellet hops produce a compact, well-defined trub cone; leaf/whole hops form a loose floating mass that is harder to separate; cryo hops (lupulin powder) produce minimal trub; format affects the quality of the separation
- **Wort clarity outcome** — even with a perfect trub cone, wort transferred from the whirlpool carries some dissolved protein and polyphenols that will form cold break during chilling; the whirlpool removes hot break particulate; cold break (chill haze) forms during chilling and is a separate precipitate

## Behavior
```
Given: wort at end of boil (or at target whirlpool temperature if cooling first)
Apply: stir vigorously in one direction → add whirlpool hops if desired
       → allow to spin freely → rest 10–30 minutes until trub cone forms at center
Yield: clear wort at outer vessel wall ready for transfer to chiller
       + trub cone containing hot break and hop material at center bottom (left behind)
       + additional hop aroma/biotransformation character if whirlpool hops added
```

## Interactions
- **boil** — whirlpool immediately follows boil; wort enters the whirlpool at boiling temperature and may be cooled during the stand
- **hop** — whirlpool hop additions are a distinct hop operation from kettle additions; different temperature = different chemistry = different outcome
- **chill** — whirlpool precedes chill; the trub left behind stays in the kettle while clear wort is transferred to the chiller
- **temperature** — whirlpool temperature determines the aroma/bitterness balance of late hop additions; this is an intentional control variable
- **transfer** — the draw-off point is on the outer wall, above the trub cone; transfer begins from this point

## Failure Modes
- **Disturbing the trub cone** — stirring or jostling the kettle after the cone forms re-suspends trub into the clear wort; the separation is undone
- **Drawing too low** — pulling wort from too close to the bottom of the kettle sucks trub into the transfer; a dip tube with a filter or careful height control prevents this
- **Too-short rest** — cone hasn't fully formed at 5 minutes; 10 minutes minimum; 15 minutes more reliably
- **High-temperature whirlpool hops expecting aroma** — adding hops above 195°F drives off aromatics before they can be retained; temperature control during stand matters for the intended outcome
- **Ignoring whirlpool IBU contribution** — late hop additions do isomerize, especially early in the stand; calculators that ignore whirlpool IBU underestimate actual bitterness

## Composes Into
- **hot-side-clarity** — whirlpool is the primary hot-side clarification step
- **hop-schedule** — whirlpool additions are the third category of hop addition (after first-wort and kettle), with distinct temperature and flavor contribution
- **modern-ipa** — the biotransformation character of contemporary IPAs depends critically on whirlpool technique

## uncode.it Analog
**partition** — Whirlpool is `partition`: it takes a mixed collection (wort with dissolved compounds + suspended solids) and divides it into two groups — clear wort worth keeping and trub to discard — using a physical property (density + centrifugal force) as the predicate. Like `partition(wort, isClear)` which returns two lists, whirlpool returns two zones: the clear outer ring and the trub cone. The brewer draws from one and leaves the other.
