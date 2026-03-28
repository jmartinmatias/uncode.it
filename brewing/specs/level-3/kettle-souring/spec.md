---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: loop
---

# Kettle-Souring — L3 Brewing Technique

## Primitive
A pre-boil biological acidification technique in which wort is inoculated with Lactobacillus and held at 100–115°F for 24–48 hours to produce lactic acid, then boiled to sterilize and fix the acidity before standard fermentation proceeds.

## Role
Kettle-souring is the dominant modern technique for producing sour beers quickly and predictably. Traditional lambic fermentation (`mixed-fermentation`, `turbid-mashing`) requires 1–3 years. Kettle souring produces similar lactic acidity in 24–48 hours, in a controlled environment, with predictable results and no dedicated barrel infrastructure.

The technique exploits Lactobacillus's single requirement: warmth and sugar with minimal oxygen. Given these conditions, Lactobacillus converts wort sugars to lactic acid at a rate of approximately 0.1–0.3 pH units per hour. The target is typically pH 3.2–3.5 (Berliner Weisse) or 3.5–3.8 (Gose, sour IPA). Once target pH is reached, the wort is boiled — killing the Lactobacillus and fixing the acidity — then cooled and fermented with standard Saccharomyces.

Styles enabled: Berliner Weisse, Gose, American sour ales, sour IPA, Brut sour, Lichtenhainer. The technique puts sour beer production within reach of any brewer with a mash tun and the ability to hold temperature.

## Properties
- **Lactobacillus source** — commercial Lactobacillus cultures (Omega OYL-605, Goodbelly probiotic shots, grain husks); commercial cultures are more predictable and faster
- **Target temperature** — 100–115°F; below 100°F activity slows dramatically; above 120°F Lactobacillus is killed
- **Target pH** — 3.2–3.5 for very tart; 3.5–3.8 for moderate; above 3.8 sourness will be subtle in finished beer
- **Oxygen exclusion** — Lactobacillus is homofermentative at low oxygen; oxygen promotes heterofermentation producing acetic acid (vinegar); purge headspace with CO2 before incubation
- **Hop inhibition** — Lactobacillus is highly sensitive to iso-alpha acids; do not add hops before souring; if hops must be in the wort, use diastatic or non-hopped wort

## Behavior
```
Given: wort at target OG, cooled to 150°F (pasteurized but below Lactobacillus kill temp)
Apply: cool to 110°F → pitch Lactobacillus → purge headspace with CO2
       → hold at 100-115°F for 24-48h → measure pH every 8-12h
       → when target pH reached: boil 60-90 min (fixes acidity, sterilizes, adds hops)
       → chill → pitch Saccharomyces → ferment normally
Yield: sour wort at target pH, boiled and sterile, ready for clean Saccharomyces fermentation
       → finished beer with clean lactic acidity, style-appropriate flavor
```

## Interactions
- **acidify** — kettle-souring is biological acidification; `acidify` (L1) is chemical acidification; both target pH reduction but through different mechanisms and at different flavor outcomes
- **measure** — pH must be monitored throughout the souring period; without measurement, the brewer cannot know when target acidity is reached
- **boil** — the boil after souring is not optional; it kills Lactobacillus, sterilizes the wort, and fixes the pH; skipping it risks contamination of the main fermentation
- **fermentation-profile** — post-boil fermentation proceeds normally with Saccharomyces; a standard fermentation-profile applies
- **hop-schedule** — hops are added after souring during the boil; the pre-sour wort must be hop-free or very lightly hopped

## Failure Modes
- **Oxygen during incubation** — Acetobacter or heterofermentative Lactobacillus activity produces acetic acid; beer smells and tastes like vinegar; caused by insufficient CO2 purging of headspace
- **Temperature too low** — souring stalls or takes 4–5 days; scheduling collapses; bacterial contamination window extends
- **Hops in pre-sour wort** — iso-alpha acids inhibit Lactobacillus; souring fails or proceeds extremely slowly; first-wort hops and any kettle additions must wait until post-sour boil
- **Over-souring** — pH drops below 3.0; Saccharomyces fermentation is impaired; finished beer is mouth-puckering and unpleasant; monitor pH and stop at target
- **Skipping the boil** — wort pitched with both Lactobacillus and Saccharomyces; acetic acid develops; no control over acidity; produces unpredictable, often poor results

## Composes Into
- **berliner-weisse** — kettle-souring at pH 3.2–3.4 + minimal hops + weizen yeast fermentation
- **gose** — kettle-souring + salt and coriander addition + wheat-forward grist
- **sour-ipa** — kettle-souring + aggressive dry-hop post-fermentation; the lactic acid interacts with hop biotransformation compounds

## uncode.it Analog
**loop** — Kettle-souring is `loop`: it runs a biological process (Lactobacillus acidification) continuously until a condition is met (target pH), then terminates and passes control to the next operation (boil). Like `loop(acidify_wort, until(pH <= target))`, it is a time-bounded iterative process with a measurable exit condition. The exit condition — measured pH — is what prevents both under-souring (too short) and over-souring (too long).
