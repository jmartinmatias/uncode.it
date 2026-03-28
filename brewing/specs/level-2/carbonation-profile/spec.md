---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: result
---

# Carbonation-Profile — L2 Brewing Structure

## Primitive
The complete specification for achieving target CO2 volumes in finished beer: the style-appropriate carbonation target, the chosen method (forced carbonation or natural conditioning), and the calculated parameters required to reach that target reliably.

## Role
`carbonate` (L1) is the operation. `carbonation-profile` is the plan that operation executes against. Without it, carbonation is guesswork: "I'll add one cup of corn sugar" — which may produce 2.2 volumes in one batch and 3.1 in another because the priming sugar calculation wasn't adjusted for the actual final volume and fermentation temperature.

Carbonation is the final technical decision in beer production. It affects mouthfeel, aroma expression (CO2 carries volatile compounds out of solution when bubbles form), perceived bitterness, head formation and retention, and overall drinkability. A beer carbonated at 2.5 volumes tastes and presents differently than the same beer at 3.2 volumes. Style-appropriate carbonation is not optional polish — it is part of the style.

Two methods, each with distinct calculations:

**Forced carbonation** (kegged beer):
- CO2 dissolves into beer as a function of temperature and pressure
- The carbonation chart (Henry's Law) gives PSI for a target CO2 volume at a given beer temperature
- At 38°F and 2.5 volumes: ~10 PSI serving pressure
- At 38°F and 2.5 volumes via set-and-forget: same PSI held for 5–7 days
- At 38°F and 2.5 volumes via shake-and-force: 30–40 PSI for 30 minutes with agitation

**Natural conditioning** (bottled/casked beer):
- Residual yeast ferments a measured addition of priming sugar, producing CO2 in a sealed vessel
- Formula: `priming_sugar_g = 4.0 × target_volumes × final_volume_L - 3.0 × fermentation_temp_C × final_volume_L` (simplified; varies by sugar type)
- The residual CO2 already dissolved in beer (from fermentation temperature) must be subtracted from the target

## Properties
- **Target CO2 volumes** — style-specific: 1.0–1.5 (cask-conditioned real ale); 1.8–2.2 (English bottle-conditioned ales); 2.2–2.6 (most American ales and lagers); 2.6–3.0 (Belgian ales, wheat beers, saison); 3.0–4.0 (Berliner Weisse, Champagne, highly carbonated wheat beers)
- **Method** — forced (keg, brite tank; CO2 injected under pressure) or natural (bottle, cask, keg with priming sugar; secondary fermentation produces CO2 in sealed vessel); the method determines the calculation approach; mixed method (priming sugar in keg) is also used
- **Residual CO2** — beer retains dissolved CO2 from fermentation; residual CO2 at standard fermentation temperatures: 15°C → ~1.0 vol; 18°C → ~0.85 vol; 21°C → ~0.75 vol; must be subtracted when calculating natural conditioning additions to avoid over-carbonation
- **Beer temperature at forced carbonation** — CO2 solubility follows Henry's Law; colder beer absorbs CO2 at lower pressure; a target of 2.5 volumes at 2°C requires approximately 10 PSI; at 10°C requires approximately 17 PSI; at 20°C requires approximately 32 PSI; always carbonate at serving temperature
- **Nitrogen carbonation** — nitrogen-served beers (stouts, nitro ales) use a CO2/N2 blend (typically 25% CO2, 75% N2) at higher pressure (30–40 PSI serving); the nitrogen produces smaller, creamier bubbles than CO2 alone; nitrogen is much less soluble in beer than CO2 and does not significantly carbonate; the CO2 fraction provides the carbonation level (typically 1.1–1.3 volumes for nitro style)
- **Priming sugar types** — corn sugar/dextrose (100% fermentable; standard reference for calculators); table sugar/sucrose (100% fermentable after invertase hydrolysis; slightly higher sugar content per gram than dextrose); dried malt extract (approximately 80% fermentable; adds slight malt character); must sugar (fermentability varies by style)
- **Carbonation decay** — sealed containers maintain carbonation indefinitely if headspace oxygen is minimal and the seal is intact; pasteurized packaged beer loses carbonation slowly through permeation of the package material (especially PET plastic); cans and glass are effectively impermeable to CO2 loss

## Behavior
```
Given: target beer style → style CO2 volume range → choose target within range
       + carbonation method (forced or natural) + final beer volume + fermentation temp

Forced:
  Apply: use carbonation chart → PSI = f(target_volumes, beer_temp)
  Yield: PSI setting and method (set-and-forget / shake-carbonate / spunding valve)

Natural:
  Apply: residual_CO2 = f(fermentation_temp)
         addition_CO2_needed = target - residual_CO2
         priming_sugar_g = addition_CO2_needed × volume_L × sugar_factor
  Yield: priming sugar type, weight, and conditioning temperature/duration
```

## Interactions
- **carbonate** — the L1 operation executes the carbonation-profile's plan
- **yeast-profile** — natural conditioning requires viable yeast; yeast-profile determines whether enough yeast remains after fermentation and cold-crash to condition the beer
- **fermentation-profile** — fermentation temperature (from the fermentation-profile) determines residual CO2, which affects the natural conditioning calculation
- **package** — packaging (keg, bottle, can) determines which carbonation method is available and constrains the carbonation-profile's method choice
- **measure** — carbonation can be measured (with a carbonation meter or via pressure gauge at equilibrium); the result should be logged

## Failure Modes
- **Not accounting for residual CO2 in natural conditioning** — beer fermented at 68°F has ~0.85 volumes residual CO2; ignoring this and adding priming sugar for 2.5 volumes total produces 3.35 volumes; over-carbonated, potentially dangerous in bottles
- **Forcing warm beer** — CO2 does not dissolve efficiently above 45°F; forcing carbonation at serving temperature without adjusting PSI for temperature takes days longer and produces inconsistent carbonation
- **Wrong priming sugar calculation for volume** — calculating for 5 gallons when the actual yield was 4.2 gallons; 19% over-carbonated
- **No style research** — carbonating an English bitter to 2.8 volumes (American ale range) destroys the style; the mouthfeel and aroma presentation are fundamentally wrong
- **Conditioning too cold** — yeast requires minimum 60–65°F for natural conditioning; conditioning at cellar temperature (55°F) extends conditioning time dramatically or produces flat beer

## Composes Into
- **recipe** — carbonation target and method are a first-class component of any complete recipe specification
- **packaging-day** — the carbonation-profile is executed on packaging day; its parameters determine the day's procedures
- **style-guide** — carbonation ranges are among the most precisely defined style parameters in the BJCP guidelines

## uncode.it Analog
**result** — Carbonation-profile is `Result<CarbonatedBeer, CarbonationError>`: it describes both the successful outcome (target CO2 volumes achieved, method and parameters defined) and the failure modes (over-carbonation, flat beer, bottle bombs). Like `Result` which makes success and failure paths explicit, carbonation-profile makes the target state and the calculation path to it explicit — and the failure modes that occur when the calculation is skipped or wrong are enumerable and predictable.
