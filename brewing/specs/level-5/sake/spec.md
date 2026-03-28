---
reviewed: 2026-03-28
level: L5
type: family
uncode_analog: zip
---

# Sake — L5 Brewing Family

## Primitive
Fermented rice where koji mold (Aspergillus oryzae) provides saccharification concurrently with Saccharomyces fermentation; the only grain-based fermented beverage family where saccharification and fermentation run in parallel in the same vessel rather than sequentially.

## Role
Every grain-based beer form in L5 — ale, lager, sour, wild-ale — saccharifies through malting: the grain germinates, activates its own amylase enzymes, those enzymes are halted by kilning, and then reactivated in the mash. Saccharification completes before fermentation begins. Sake solves the same problem — converting grain starch to fermentable sugar — through an entirely different mechanism: a mold.

Koji (Aspergillus oryzae) is grown on steamed rice, producing amylase and protease enzymes outside the grain. When koji rice is added to the fermentation vessel alongside water and yeast, saccharification and fermentation begin simultaneously. The mold's amylases continuously break starch into glucose; the yeast immediately ferments that glucose to alcohol. Neither process waits for the other. This parallel architecture — known as multiple parallel fermentation — is what enables sake to reach 18–22% ABV naturally without fortification, the highest alcohol content of any naturally fermented beverage: yeast never faces a sugar-spike, because glucose is delivered continuously at the rate koji produces it.

The fermentation is built in three addition stages (sandan shikomi) over four days, each adding more koji rice, steamed rice, and water — gradually scaling the fermentation while the temperature is managed carefully between enzyme-optimal (30–35°C) and yeast-optimal (5–15°C for premium styles).

## Properties
- **Koji** — Aspergillus oryzae grown on steamed rice; produces amylase and protease; the saccharification engine; grown for 40–50 hours at 30–35°C before addition
- **Rice polishing (seimaibuai)** — percentage of rice grain remaining after polishing; junmai daiginjo ≤50% remaining; lower seimaibuai = more refined, fruity character; higher = more rice/umami character
- **Sandan shikomi** — three-stage addition: hatsuzoe (day 1) → nakazoe (day 3) → tomezoe (day 4); each stage adds koji rice, steamed rice, and water in increasing volumes
- **Fermentation temperature** — 5–15°C for ginjo/daiginjo (slow, fruity); 15–20°C for futsushu (faster, fuller umami); temperature is the primary ginjo quality control variable
- **Moto (yeast starter)** — concentrated yeast population built before main fermentation; traditional kimoto uses wild LAB; modern sokujō uses added lactic acid
- **ABV** — 14–22% naturally; highest naturally fermented alcohol of any major beverage family

## Behavior
```
Given: polished steamed rice; koji rice (A. oryzae-inoculated rice); yeast starter (moto/shubo)
Apply: sandan shikomi over 4 days → parallel koji saccharification + Saccharomyces fermentation
       → 3-4 weeks total fermentation at style-appropriate temperature
       → press (joso) → clarify → pasteurize (or not, for namazake)
Yield: sake with rice-derived character and defined ester profile;
       smooth high-alcohol fermentation product from concurrent saccharification-fermentation
```

## Interactions
- **measure** — brix and gravity measurements guide sandan shikomi addition timing; sake-specific Baumé measurements common
- **temperature** — the primary quality control variable; 5–10°C for daiginjo; 15–20°C for table sake; 30–35°C for koji cultivation (not fermentation)
- **water-adjustment** — soft water (Fushimi, Niigata) → lighter, more delicate sake; hard water (Nada, "miyamizu") → fuller, drier sake; water mineral profile is a regional quality differentiator
- **yeast-profile** — Brewing Society of Japan yeast strains (No. 7, 9, 14, 18) define ester character; No. 9 → apple ester; No. 14 → floral, ginjo character
- **co2-purging** — finished sake is highly susceptible to oxidation; handling under CO2 or nitrogen is standard

## Failure Modes
- **Koji underdevelopment** — insufficient amylase production from inadequate growth time or temperature; saccharification stalls; stuck fermentation at high residual sugar
- **Fermentation temperature too high** — premium sake yeast produces harsh fusel notes above 18°C; the entire ginjo quality structure collapses without cold fermentation discipline
- **Hiochi contamination** — Lactobacillus hiochinensis; sake-specific spoilage bacteria that tolerates the high-alcohol, low-pH environment; produces mousy, unpleasant off-flavors in finished sake
- **Rice under-polishing for style target** — attempting daiginjo character with insufficient polishing; the lipids and proteins in the outer rice grain produce harsh, heavy character that cold fermentation cannot remedy
- **Premature pressing** — pressing before fermentation is complete; residual starch and sugar; unstable product

## Composes Into
- **ginjo-sake** — the apex expression: ≥40% rice polished away, cold fermentation, fruity ester character; the sake world's equivalent of a grand cru
- **namazake** — unpasteurized fresh sake; must be cold-chain throughout; seasonal freshness character that disappears within months
- **doburoku** — unfiltered farmhouse sake; home-production tradition; cloudy, lower-alcohol, more acidic

## uncode.it Analog
**zip** — Sake is `zip`: it runs two independent processes (koji saccharification and Saccharomyces fermentation) in parallel on the same substrate, and the outputs of each continuously feed the other — koji's glucose feeds the yeast; yeast's alcohol and CO2 suppress koji's competing organisms. Like `zip(saccharification_stream, fermentation_stream)` which interleaves two parallel streams element by element, sake produces its character from the continuous simultaneous operation of two biological processes rather than their sequential application.
