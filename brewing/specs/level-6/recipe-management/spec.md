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
- **Recipe specification** — complete parameterization: grain bill, hop schedule, yeast, water profile, process parameters
- **Version history** — each batch is a version; changes documented with rationale
- **Batch records** — actual vs. target for every parameter; gravity readings, temperatures, times, observations
- **Scaling support** — recipe scaling calculations with efficiency and utilization corrections
- **Ingredient tracking** — lot numbers for ingredients; enables tracing quality variations to raw materials
- **Collaboration** — shared access for multiple brewers; consistent execution across staff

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
