---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: decorate
---

# Fruit Addition — L3 Brewing Technique

## Primitive
The addition of fruit — in fresh, frozen, puree, juice, or freeze-dried form — to beer at a defined process point to contribute flavor, aroma, color, and fermentable sugar; the technique governing form selection, timing, quantity, and microbial management.

## Role
Fruit is the most commonly mishandled ingredient in craft brewing. The mistakes are systematic: adding fruit too early (flavor volatilizes during active fermentation); using the wrong form (fresh fruit introduces wild microorganisms); not accounting for the fermentable sugar fruit contributes (FG drops further than expected); not managing pectin (permanent haze in the finished beer). The fruit-addition technique is the body of knowledge that prevents these failures.

**Form selection** governs most of the other decisions:
- **Fresh/frozen whole fruit** — maximum authenticity; maximum microbial risk; pasteurize or use aseptic; highest pectin (pectinase needed); seasonal availability constrains timing
- **Aseptic puree** — commercially pasteurized; low microbial risk; consistent; no pectin issues; common in commercial production
- **Juice** — fermentable sugars only; minimal pulp flavor; appropriate for subtle fruit character or sugar addition
- **Freeze-dried powder** — concentrated; shelf-stable; no water addition to the beer; expensive; excellent for dry-hopping-style aromatic additions at secondary

**Timing** is the other critical variable:
- **Primary fermentation addition** — fruit ferments alongside wort; most fruit character is driven off with CO₂; color may extract but flavor/aroma diminishes; not recommended for aromatic fruit character
- **Secondary/conditioning addition** — pitched into fermenter after primary fermentation ceases; fruit sugars ferment cleanly; aroma and flavor compounds preserved; the standard approach
- **Dry-fruit addition** — added post-fermentation and cold (like dry-hopping); no further fermentation; maximum aromatic preservation; appropriate for fresh, delicate fruit character

## Properties
- **Form** — fresh/frozen, aseptic puree, juice concentrate, freeze-dried powder; each with different microbial risk, pectin content, fermentable sugar, and flavor intensity
- **Addition rate** — typical range 0.25–2 kg/L depending on form and intensity target; freeze-dried requires 5–10× less mass than fresh for equivalent flavor
- **Fermentable sugar contribution** — fresh fruit adds 40–60 g/L fermentable sugar; drops FG 4–8 points; must be included in FG calculation and carbonation priming calculation
- **Pasteurization** — fresh fruit added to beer at ambient temperature requires pasteurization (65°C for 15–20 minutes) or aseptic sourcing to prevent Acetobacter and wild yeast contamination
- **Pectin management** — stone fruits and apples are high-pectin; pectinase added with the fruit prevents permanent pectin haze
- **Contact time** — secondary fruit addition typically 3–7 days contact for aroma extraction; longer contact increases fruit character intensity up to saturation point, then diminishing returns

## Behavior
```
Given: base beer at defined state (post-primary or post-fermentation); target fruit character
Apply: select form based on microbial risk tolerance and flavor target
       → pasteurize or verify aseptic if adding fresh/frozen fruit
       → add pectinase if high-pectin fruit
       → add at target process point (secondary or dry-fruit timing)
       → measure gravity if fermentable; allow fruit fermentation to complete
       → remove fruit solids or rack off before packaging
Yield: beer with fruit character integrated at target intensity;
       color, aroma, flavor, and residual sweetness from selected form and contact time
```

## Interactions
- **enzyme** — pectinase addition with high-pectin fruit; exogenous-enzyme technique applies within fruit-addition
- **measure** — gravity measurement required after fermentable fruit addition to confirm fermentation complete before packaging; residual fermentable fruit sugar causes overcarbonation
- **carbonation-profile** — fermentable fruit sugar drops FG; priming sugar calculation must account for the lower terminal gravity and any residual fruit sugar
- **sanitation** — fresh fruit is the most common source of Acetobacter and wild yeast contamination in otherwise clean fermentations; pasteurization protocol is mandatory
- **cold-crash** — cold-crashing after fruit contact causes fruit solids and yeast to compact; simplifies racking off fruit and clarifying the beer

## Failure Modes
- **Primary fermentation addition** — aromatic fruit added during active fermentation; CO₂ strips volatile fruit esters; beer smells of fermentation, not fruit; color extracts, character does not
- **Unpasteurized fresh fruit** — introducing viable wild yeast and Acetobacter with fresh fruit; beer sours or vinegars uninvited
- **No gravity check before packaging** — residual fermentable sugar from fruit addition; overcarbonation in sealed packages; bottle bombs
- **No pectinase with high-pectin fruit** — raspberry, peach, apricot without pectinase; permanent non-chill-haze; beer appears permanently cloudy
- **Over-extraction** — fruit on contact for 3+ weeks; jammy, cooked, degraded character replaces fresh fruit aroma; 3–7 days is the typical target

## Composes Into
- **fruited-sour** — fruit addition to a kettle sour or mixed-fermentation sour base; one of the dominant modern sour beer applications
- **fruit-wheat** — classic fruit addition to a wheat beer base (raspberry witbier, blueberry hefeweizen)
- **barrel-fruit** — fruit added to barrel-aged beer for integrated complexity

## uncode.it Analog
**decorate** — Fruit addition is `decorate`: it wraps the base beer with an additional layer of fruit character — flavor, aroma, color, and texture — without replacing the base beer's structure. Like the decorator pattern which adds behavior to an object by wrapping it in a new object that delegates to the original while adding new capabilities, fruit addition wraps the base beer with fruit character while the base beer's malt structure, bitterness, and fermentation character remain intact beneath. The decoration can be removed (conceptually) to reveal the original; the original was not changed, only extended.
