---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: filter
---

# Fining — L3 Brewing Technique

## Primitive
The addition of clarifying agents to beer to accelerate the precipitation of suspended yeast, proteins, and polyphenols through chemical attraction, charge neutralization, or enzymatic action — producing clarity faster and more completely than cold-crashing alone.

## Role
Suspended particles in beer carry electrical charges. Yeast cells are negatively charged. Many haze-forming proteins are positively charged. Fining agents work by introducing oppositely charged particles that attract and bind to the suspended material, forming larger aggregates heavy enough to fall out of suspension. Cold-crashing uses temperature to achieve the same goal through a different mechanism; fining uses chemistry. The two compose — cold-crash + fining produces results neither achieves alone.

Different fining agents target different particle types and work at different stages:

**Kettle finings** (added to hot wort):
- **Irish moss** (carrageenan) — negatively charged; attracts positively charged proteins during the boil; improves hot break formation and wort clarity
- **Whirlfloc** — refined carrageenan tablet; same mechanism as Irish moss; more consistent dosing

**Post-fermentation finings** (added to cold beer):
- **Gelatin** — positively charged; attracts negatively charged yeast; highly effective at dropping yeast; not suitable for vegans
- **Isinglass** — positively charged collagen from fish bladders; traditional English ale fining; gentler than gelatin; produces brilliant clarity in cask ale
- **Biofine Clear** — liquid silica sol; negatively charged; attracts positively charged proteins; often used in combination with gelatin (gelatin drops yeast; Biofine drops proteins)
- **Bentonite** — clay mineral; negatively charged; strips positively charged proteins; used primarily in wine; effective but can strip flavor at high doses

## Properties
- **Charge specificity** — each fining agent targets particles of opposite charge; no single agent removes everything; combinations address both yeast and protein haze
- **Temperature dependence** — gelatin and isinglass work best at cold crash temperatures (32–38°F); adding to warm beer produces poor results
- **Contact time** — 24–48 hours minimum for gelatin; 3–7 days for isinglass; some finings require longer
- **Dose sensitivity** — over-fining (especially bentonite) can strip flavor compounds along with haze; use minimum effective dose
- **Style appropriateness** — intentionally hazy styles (NEIPA, Hefeweizen) should not be fined; clarity is a defect in these styles

## Behavior
```
Given: cold-crashed beer (32-38°F) with suspended yeast and/or protein haze
Apply: select fining agent(s) based on haze type (yeast: gelatin/isinglass; protein: Biofine/bentonite)
       → prepare per agent instructions (gelatin: bloom in cold water, heat to dissolve)
       → add to cold beer → mix gently → rest 24-72h undisturbed
Yield: precipitated haze material on vessel bottom
       → clear beer above, ready to package without disturbing sediment
```

## Interactions
- **cold-crash** — fining composes with cold-crash; cold temperature is a prerequisite for gelatin and isinglass; cold-crash creates the environment fining operates in
- **transfer** — fining precedes the final transfer to packaging; racking off the fining sediment is as important as racking off yeast cake
- **yeast-profile** — high-flocculation strains often need no fining; low-flocculation strains benefit most; strain flocculence determines whether fining is required
- **style** — hazy styles explicitly exclude fining; clarity styles (Pilsner, Helles, English Bitter) benefit most
- **package** — cask ale uses isinglass added to the cask itself; bottle-conditioned beers require live yeast and cannot be over-fined

## Failure Modes
- **Adding to warm beer** — gelatin and isinglass are ineffective above 45°F; the proteins denature rather than binding to target particles
- **Over-fining with bentonite** — strips hop aroma and malt character along with proteins; produces clean but thin, characterless beer
- **Fining a hazy style** — NEIPA clarity is a defect; fining strips the biotransformation compounds that produce the style's characteristic tropical character
- **Not allowing contact time** — removing beer from finings after 12 hours instead of 48; precipitation is incomplete; clarity improvement is minimal
- **Disturbing sediment during packaging** — the fining cake is loose and easily re-suspended; careless racking undoes the clarification

## Composes Into
- **cask-ale** — isinglass fining in cask is the traditional English method; defines the style's characteristic brilliance
- **packaging-day** — fining is the final clarification step before packaging; the two operations sequence together
- **bright-beer** — the quality state of commercially acceptable clarity; fining is the primary technique for achieving it without filtration

## uncode.it Analog
**filter** — Fining is `filter` at the molecular level: it applies a predicate (charge attraction) to separate wanted material (clear beer) from unwanted material (yeast, proteins, polyphenols). Unlike mechanical filtration which passes beer through a physical barrier, fining inverts the approach — it brings the filter medium into the beer, attracts the unwanted particles to it, and then gravity removes the entire complex from suspension. The result is the same: `filter(isClear, beer)`.
