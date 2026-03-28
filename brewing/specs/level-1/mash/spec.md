---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Mash — L1 Brewing Primitive

## Primitive
Steep milled malt in hot water at a defined temperature to activate enzymes that convert starch to fermentable and unfermentable sugars.

## Role
The mash is the enzymatic heart of brewing. When milled malt meets hot water at the right temperature and pH, the amylase enzymes trapped in the grain activate and systematically break down starch into sugars yeast can ferment. Beta-amylase cleaves maltose from starch chains (fermentable); alpha-amylase chops starch chains at random points into larger, less fermentable fragments (dextrins). The temperature determines which enzyme dominates. A 45–60 minute rest at the right temperature in a pH 5.2–5.4 environment converts the grain's starch almost completely. This is where wort becomes sweet and fermentable; everything from pitch to packaging follows from the mash.

## Properties
- **Duration** — typically 60 minutes; well-modified malt may convert in 30; under-modified may need 90
- **Temperature** — 62–72°C; specific temperature determines fermentability ratio
- **pH** — 5.2–5.4 for optimal enzyme activity
- **Liquor-to-grist ratio** — typically 2.5–3.5 L/kg; affects enzyme concentration and extraction efficiency
- **Iodine test** — iodine turns blue-black in presence of unconverted starch; turns amber when conversion is complete

## Behavior
```
Given: milled grain at defined grist; hot water at target temperature and pH
Apply: hold at mash temperature for 45–90 minutes
Yield: sweet liquid (wort precursor) with defined fermentability ratio;
       starch converted to maltose (fermentable) and dextrins (body)
       according to temperature profile
```

## Interactions
- **temperature** — directly controls enzyme balance; the most critical mash variable
- **pH** — must be 5.2–5.4 for optimal enzyme performance
- **water** — water mineral composition determines pH and enzyme environment
- **malt** — modification level and enzyme content determine mash requirements
- **lauter** — follows mash; separates sweet wort from grain solids

## Failure Modes
- **Incomplete conversion** — starch remains; starchy, hazy wort; low gravity; potential fermentation issues
- **Too hot** — enzyme denaturation above 76°C (mash-out); conversion stops
- **Wrong pH** — enzyme efficiency drops; harsh extraction; flavor consequences
- **Too thick a mash** — enzyme concentration insufficient to convert all starch

## Composes Into
- **wort** — the liquid produced by mashing is the precursor to wort
- **step-mashing** — technique that uses multiple temperature rests within the mash operation
- **recipe** — mash temperature and duration are core recipe specifications

## uncode.it Analog
**apply** — Mash is the `apply` primitive in operation form: it applies the enzymatic function to the starch substrate. Like `apply(function, argument)` which produces a transformed result by executing the function on the input, mashing applies amylase enzymes to malt starch and produces wort. The operation is defined by function (enzyme), substrate (starch), and conditions (temperature, pH, time).
