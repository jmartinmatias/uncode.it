---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: version-control
---

# Recipe Management — L6 Brewing Primitive

## Primitive
The system for documenting, scaling, iterating, and maintaining the history of every recipe brewed; the knowledge management infrastructure that preserves brewing intent across batches and personnel.

## Role
Recipe management is the brewery's institutional memory. Without it, recipes exist only in the head of the brewer who developed them — unscalable, undocumentable, lost when the brewer leaves. With a proper recipe management system, every batch is a documented iteration of a recipe with version history: what changed, when, why, and what the result was. Recipe management enables scaling (from homebrew to commercial), delegation (another brewer can brew the same recipe), and iteration (systematic improvement rather than accidental variation). Brewing software (Brewfather, BeerSmith, Ekos) provides the tool layer; the discipline of documentation provides the human layer.

## Properties
- **Recipe specification completeness** — a complete recipe captures: grain bill (each ingredient in kg or %, potential, lovibond, supplier); hop schedule (variety, form, alpha acid %, quantity, addition time, timing reference); yeast (strain, source, pitch rate, starter spec, fermentation temp profile, FG target); water profile (mineral targets, pH target, acid additions); process parameters (mash temp, mash thickness, mash time, sparge volume, pre-boil volume, boil duration, boil-off rate, post-boil volume, transfer volume, packaging target volume); OG, FG, ABV, IBU, SRM targets with acceptable ranges; packaging specifications (carbonation target, fining additions, lagering time)
- **Version control** — each batch produces a version of the recipe; changes between versions are documented with rationale ("increased Citra from 50g to 70g — added brightness to the finish; BU:GU needed adjustment from 0.48 to 0.56 after gravity increase"); without rationale, version history answers "what changed?" but not "why?" — the why is what enables learning; version numbers are linked to batch records
- **Batch records — actual vs. target** — recording the target without the actual is documentation theater; every target parameter needs a corresponding measured actual value entered post-brew: measured OG vs. target OG, measured mash pH vs. target, measured pre-boil gravity vs. expected, actual boil-off, actual FG at terminal, DO at packaging; the gap between target and actual is the primary diagnostic tool for process drift
- **Scaling and efficiency corrections** — recipe software (Brewfather, BeerSmith, Ekos, OrchestratedBeer) calculates ingredient quantities for target batch size and efficiency; PPG-based grain utilization correction adjusts for measured vs. expected efficiency; hop utilization corrections adjust for gravity (higher gravity = lower utilization), form (pellet vs. whole), and addition time; water volume calculations account for grain absorption, boil-off, trub losses, and transfer dead spaces
- **Ingredient lot tracking** — raw material lots (malt crop year and lot, hop harvest year and lot, yeast generation) introduce batch-to-batch variation that can only be traced when lot numbers are recorded; a quality shift that appears recipe-related may be traced to a different malt lot with different protein content or a hop lot with different alpha acid — lot tracking makes this investigation possible
- **Formulation tools** — EBC/SRM color calculation (Morey formula: SRM = 1.4922 × MCU^0.6859, where MCU = sum of (grain lb × Lovibond) / batch gallons); IBU calculation (Tinseth, Rager, or Garetz formula, each with different assumptions about utilization curves); attenuation calculation from measured apparent attenuation and real attenuation correction; water chemistry calculators (Bru'n Water, BrewUnited); carbonation calculator (temperature × pressure from dissolved CO₂ table)
- **Collaboration and access control** — multi-brewer operations require shared access to recipes and batch records; cloud-based recipe management (Brewfather Teams, Ekos commercial) allows concurrent access with permission levels; preventing unauthorized recipe changes while allowing all brewers to submit batch records requires role-based access; homebrew clubs use shared Brewfather accounts or Google Sheets as low-overhead solutions

## Behavior
```
Given: brewery with multiple recipes across product lines; multiple brewers; ongoing iteration
Apply: document every recipe fully; record every batch against specification;
       version recipes when changes are made; link batch outcomes to recipe versions
Yield: institutional knowledge preserved; consistent execution enabled;
       systematic improvement through documented iteration
```

## Interactions
- **recipe** — recipe management is the system that contains and maintains recipes
- **process-consistency** — recipe management enables consistency through documentation
- **quality-control** — QC results feed back into recipe management as batch records

## Failure Modes
- **Undocumented recipes** — knowledge in brewer's head; leaves with them
- **No version control** — recipe changes not tracked; cannot identify when quality shifted
- **Target vs. actual conflation** — recording intended values rather than measured values; false documentation
- **Software without discipline** — using software but not documenting every batch; gaps in record

## Composes Into
- **process-consistency** — recipe management is the documentation infrastructure for consistency
- **quality-control** — batch records are the longitudinal quality data set

## uncode.it Analog
**version-control** — Recipe management is the `version-control` primitive: it tracks the complete history of every recipe across batches, maintains the relationship between recipe intent and batch outcomes, and enables rollback (brew the previous version) when a change produces worse results. Like `version-control` that makes code change history navigable and recoverable, recipe management makes brewing history navigable and learnable.
