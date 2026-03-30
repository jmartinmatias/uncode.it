# Brewer Feedback — Round 1
**Date:** 2026-03-29
**Session:** Belgian golden strong (Duvel-style) — standard, novel (ginjo transposition), and experience design
**Logs produced:** duvel-std-001, duvel-novel-001, duvel-exp-001

---

## What Worked Well

### The operator vocabulary is genuinely useful

The 14 Layer 1 operators cover the actual design space of recipe innovation without overlap that would create decision paralysis. When sitting down to design the novel Duvel, the choice between `substitute`, `transpose`, `add`, and `cross` was clear and consequential — each would have produced a meaningfully different log. `transpose` was the right call because the ginjo technique is *alive* in sake (not extinct), and the goal was to carry the mechanism, not just the aesthetic.

The SELECTION_GUIDE.md is the correct entry point for first-time use and deserves prominent placement in the UI. The disambiguations at the bottom ("substitute vs. add", "cross vs. substitute", etc.) are excellent and save wasted time. These should appear inline whenever a user is hovering on an operator in the workbench, not only in a reference document.

### The template structure maps correctly to how a brewer thinks

The TEMPLATE.md progression — Observation → Hypothesis (Mechanism / Expected delta / Failure mode) → Parameters → Brew Record → Sensory → Assessment → Next — is the actual structure of a well-run brewing experiment. The `failure_mode` field is the most valuable discipline: it forces the brewer to specify upfront what "wrong" looks like, which prevents confirmation bias when evaluating results. This is easily the best element of the system.

The `next` field at the end is correct in spirit but needs a stronger convention. In the examples, "Next" sections vary widely in specificity. There should be a convention: the Next entry must specify at minimum one concrete operator, one target spec, and one parameter to change. Free-text "Next" sections drift toward vague intentions that never become actual log entries.

### The four-layer model maps real innovation types correctly

The distinction between Layer 1 (what's in the beer), Layer 2 (how it reaches the drinker), Layer 3 (institutional), and Layer 4 (knowledge infrastructure) maps accurately to decisions that are genuinely different in kind. The common failure in brewery innovation programs is to conflate Layer 1 and Layer 2 decisions — to change the recipe when the actual problem is the encounter format, or vice versa. The layer model prevents this.

`unfold` in Layer 2 is particularly well-designed. The signature `unfold(beer, timeline)` correctly identifies that the *trajectory* is the product, not any single state. This allowed the temperature-trajectory experience (duvel-exp-001) to be designed as a coherent product concept rather than a gimmick. Without the operator language, the same concept would have been described as "serve it warm" — which misses the design logic entirely.

### The NOVELTY_MAP.md creates strategic visibility

The operator × spec matrix showing open/partial/explored cells is the right tool for identifying high-value innovation territory. At a glance, it shows that the entire belgian-complexity tradition is open across all Layer 1 operators — which is both an opportunity and a diagnostic: why hasn't any operator been applied? Is it a gap in the log, or a gap in the actual program?

The "Open Territory Priorities" section at the bottom of NOVELTY_MAP.md is particularly useful — it moves from "here is empty space" to "here is empty space adjacent to existing data, which makes it actionable." This cross-referencing of map position with existing experimental data is exactly right.

---

## What Was Confusing or Missing

### The `base_spec` field in log frontmatter lacks a defined value set

The frontmatter specifies `base_spec: belgian-strong-ale` — but `belgian-strong-ale` does not exist as a slug in the spec library. The available slugs at L5 are `ale`, `lager`, `sour`, `wild-ale`, etc. At L7 the closest is `belgian-complexity`. There is no L8 spec for Belgian golden strong.

This creates an immediate problem: the frontmatter field points at a spec that doesn't exist, which means no UI can validate or cross-link it. The logs.json example entries use compound references like `ale/L5, dry-hopping/L3` — but the template doesn't explain this convention anywhere, and the frontmatter schema docs don't define what is a valid base_spec value.

**Fix needed:** Define the valid `base_spec` format formally. Either: (a) require exact slug/level pairs like `ale/L5`; (b) allow free-text but validate against known slugs; or (c) add a "working spec" mechanism where `belgian-strong-ale` can be declared as a provisional L8 spec target at the time the first log references it. Option (c) is the most useful because it turns every novel log entry into a potential spec promotion candidate.

### No Belgian strong ale spec exists at any level

The Duvel style is one of the most commercially influential Belgian styles — yet there is no spec for it anywhere in L0–L9. The L7 `belgian-complexity` spec describes the *tradition* but not the style. There is no L8 evolution pattern that covers the emergence of the Belgian golden strong as a commercial category. This is a meaningful gap.

For a brewer trying to anchor a Duvel-style recipe, the system offers no reference point for what the style *requires* — OG range, typical attenuation targets, which malts are canonical, what distinguishes it from a tripel. The `fix` operator applied to a non-existent spec produces a floating reference that cannot be promoted.

**Fix needed:** Add `belgian-golden-strong` (or `belgian-strong-ale`) as an L8 spec. At minimum, document the key parameters: OG 1.070–1.080, FG 1.006–1.010, ABV 8–9.5%, SRM 2–4, IBU 25–35, candi sugar as required adjunct, WY3787-family yeast as canonical organism, 4.0 vol CO2 target.

### Layer 2 operators are underdeveloped in the NOVELTY_MAP

The Layer 2 encounter operator map shows every cell as `open` for all L5 families. But there are no examples in `innovation/logs/examples/` of any Layer 2 log. The `branch-001-whirlpool-sweep.md` example uses `branch` but treats it as a Layer 1 product experiment (testing process parameters), not as a Layer 2 product-family encounter design. This conflation blurs the layer distinction.

The absence of any Layer 2 example means a brewer designing their first experience log has no model to work from. The template is generic across all layers; a Layer 2 log for `unfold` or `curate` has fundamentally different content than a Layer 1 recipe log.

**Fix needed:** Add at least one Layer 2 example log to `innovation/logs/examples/` — ideally for `stage` or `unfold`, since those are most tractable as first-time examples. The template itself should bifurcate: a recipe log template (Layer 1) and an encounter log template (Layer 2), because the `Brew Record` and `Sensory evaluations` sections of the current template don't map correctly to Layer 2 logs.

### The status field doesn't capture abandoned hypotheses

The current status values are: `hypothesis | brewed | assessed | confirmed | closed`. There is no status for a hypothesis that was designed but never brewed — abandoned before execution. In practice, many hypotheses are generated, found to be impractical on reflection, and set aside. Without an `abandoned` status (or equivalent), the NOVELTY_MAP cannot distinguish between "nobody thought of this" (open) and "somebody thought of this, generated a log, and decided not to brew it."

**Fix needed:** Add `abandoned` as a valid status value. Include a required field `abandoned_reason` if status is abandoned. This turns a dead log entry into useful signal: it tells future brewers why this path was not taken.

### The Brew Day Plan has no canonical home in the template

The TEMPLATE.md has no section for a pre-brew day checklist. The `duvel-standard-001` log needed a detailed brew day plan — a checklist the brewer carries to the kettle — and there was nowhere to put it in the template's defined structure. It ended up embedded in the Parameters section as a non-standard addition.

**Fix needed:** Add an optional `## Brew Day Plan` section to the template between Parameters and Brew Record. This section is only relevant for first-time brews of a new recipe (not for process variation experiments), so it should be optional but explicitly named.

---

## Most Useful Operators for Innovation

**`transpose`** is the highest-leverage operator in the system. The mechanism is simple (lift a technique from domain A to domain B), but the output is reliably novel because the technique has never been applied in the target domain. The ginjo fermentation transposition from sake to Belgian strong (duvel-novel-001) is a genuine hypothesis that doesn't exist in the published literature. Every tradition contains techniques that have never been systematically applied elsewhere — the NOVELTY_MAP for `trans × tradition-families` is almost entirely open, which means `transpose` has the highest potential yield per experiment of any operator.

**`fix`** is the highest-leverage operator for *learning*. Before any `substitute` or `transpose` experiment can be meaningfully assessed, you need a clean reference. The Duvel standard recipe had to exist (`duvel-std-001`) before the ginjo variant could be evaluated against anything. `fix` is the operator that populates the baseline row in every future experiment. Without it, the novelty map fills with unanchored experiments.

**`unfold`** is the most underused Layer 2 operator. Most brewers design a beer as a fixed-point product — "this beer is X." `unfold` reframes the product as a *trajectory*, which is both more honest (all beers change over time) and more commercially differentiated. The temperature-trajectory experience (duvel-exp-001) was designed in minutes once the operator concept was clear. The concept is inherently shareable and format-defining.

**`substitute`** is the workhorse for incremental innovation and the easiest operator to explain to a non-technical audience. "We changed the yeast strain and here's what happened" is a story anyone understands.

---

## Missing Operators

### `age(beer, medium, duration)`

There is no dedicated aging operator. `unfold` covers lifecycle design, and `wood-aging` exists as a spec (L3 technique), but there is no operator specifically for the decision to age — in wood, in stainless, in concrete, in contact with specific materials. Aging is structurally distinct from `unfold` (which designs the intended trajectory) and from `add` (which adds an ingredient). Aging is a *process condition* applied to a finished beer: the beer is exposed to a medium (oak, clay, concrete, stainless) for a duration, and the medium contributes or transforms. A dedicated `age(beer, medium, duration)` operator would make this design space explicit and would compose cleanly with `partition` (same base beer, different aging vessels), `blend` (aged + fresh fractions), and `unfold` (trajectory includes defined aging checkpoints).

### `dilute(beer, ratio, target)`

High-gravity brewing (brewing at 1.5× or 2× target gravity and diluting at packaging) is a commercial technique with significant impact on flavor, efficiency, and consistency. There is no operator for dilution as a design variable. The nearest is `scale` (scale gravity), but `scale` changes the recipe process; `dilute` changes the post-fermentation state. A `dilute` operator would enable experiments testing whether high-gravity + dilution produces equivalent flavor to target-gravity brewing — a standing question in any scale-up.

### `terroir(ingredient, provenance_variable)`

The system has `narrate` for story and `substitute` for ingredient replacement, but no operator for *provenance as a design variable*. Using the same grain variety from two different maltsters, or the same hop variety from two different growing regions, is a structurally distinct experiment from substituting one variety for another. It is a `fix` on the botanical variety while varying provenance — but there is no single operator that names this as a class. A `terroir` operator would make place-of-origin explicit as a design dimension, which maps to a growing segment of craft beer positioning and to the `local-ingredient` brewing tradition.

---

## UI Features Wanted

### Inline operator signature display when composing a log

When a brewer is filling in the `operator` field in the workbench, the UI should display the operator's signature inline: `transpose(technique, source_domain, target_domain)`. This prevents the log from being too vague ("operator: transpose" with no parameters specified). The signature should ghost-in as placeholder text or as a hint below the field.

### Graph view of the derivation log (log-as-directed-graph)

The logs reference each other via `prior_log`. The data model supports a directed graph structure, but the only current view is a flat list (`logs.json`). A graph visualization — where each log is a node, `prior_log` links are edges, and color encodes status — would make the innovation program's structure visible at a glance. Clusters of confirmed experiments around a spec would be immediately visible; isolated hypotheses with no follow-on would stand out as requiring attention.

### NOVELTY_MAP interactive filtering

The NOVELTY_MAP is currently a static Markdown file. In the UI, it should be an interactive matrix where:
- Clicking a cell shows all log entries for that operator × spec combination
- Cells can be filtered by status (show only "open", show only "explored")
- The map can be filtered to a single operator to see all its applications across all specs
- The map can be filtered to a single spec to see all operators applied to it

This would make the novelty map a navigation tool rather than a reference document.

### Auto-population of `base_spec` from spec library

When a brewer types in the `base_spec` field, the workbench should autocomplete from the known spec slugs. If a brewer types a non-existent slug (like `belgian-strong-ale`), the UI should prompt: "This spec doesn't exist yet. Create a working spec stub?" This is the correct behavior — it makes every new log a potential spec-creation event.

### Sensory score aggregation and timeline chart

The sensory evaluation tables in the template (at packaging, 2 weeks, 4 weeks) generate time-series data that should be visualizable. A simple line chart per beer showing overall score vs. time, with ability to overlay multiple logs, would make the `unfold` and `iterate` operators much more powerful. Currently, the only way to see whether a beer improves with age is to manually read multiple log files side by side.

### Brew day plan / checklist mode

A separate "brew day mode" for an active log — a checklist view that the brewer can use on a phone or tablet in the brewery, checking off steps and adding inline notes — would dramatically improve real-time documentation quality. The current template is a static document format that doesn't affordably support inline note-taking during a brew.

---

## Suggestions for Spec Cards

### Add a "Typical Recipe Targets" block to L5 and L8 specs

Current L5 family specs (`ale/spec.md`, etc.) describe the family at a conceptual level but don't include typical recipe parameters. A brewer reading the `ale/spec.md` wants to know: what is the canonical OG range for this family? What attenuation range defines the family? What IBU range is family-appropriate? Adding a standardized "Recipe Parameters" block to L5+ specs would give the `fix` and `substitute` operators a quantitative anchor.

### Cross-reference map between spec and operator should be explicit

Each spec should have a section listing which operators have been applied to it, with links to the relevant derivation logs. Currently, the only way to find what has been done with a given spec is to read the NOVELTY_MAP and then manually navigate to the log files. Embedding cross-references in both directions (spec → logs that use it; log → specs it builds on) would make the knowledge graph navigable.

### Failure modes deserve more detail at L3+ specs

The L0 specs (hops, malt, yeast) have useful failure mode documentation. The L3 technique specs are less consistent. `dry-hopping` and `decoction` failure modes are crucial for any `stack` or `transpose` experiment that involves those techniques. The failure mode documentation should be treated as first-class content — not a footnote.

---

## Suggestions for the Workbench

### Log creation should enforce the three-part hypothesis before saving

The workbench should not allow saving a log with status `hypothesis` if the three required hypothesis fields (Mechanism, Expected delta, Failure mode) are empty. The template makes these fields structurally visible but nothing enforces their completion. An unenforced field is an optional field. These three fields are not optional — they are the entire point of the system.

### The pipeline.json file is present but not documented

`/ui/src/data/pipeline.json` exists but is not referenced in WORKFLOW.md, FRAMEWORK.md, or the NOVELTY_MAP. It is unclear what it contains or how it is used. If it models the OBSERVE → SELECT → ... → PROMOTE pipeline, it should be documented. If it is a UI routing artifact, it should be labeled as such. Currently it creates confusion when navigating the data directory.

### Status transitions should be gated

Status should move in one direction: `hypothesis → brewed → assessed → confirmed → closed`. The workbench should not allow moving from `brewed` back to `hypothesis` without an explicit override, and should require the Brew Record section to be non-empty before allowing `brewed` status. Status gating makes the logs more trustworthy as a data source.

---

## Overall Assessment of the System

The Brewing Innovation Algebra is a well-designed framework whose core insight — that brewing innovation is transformation of a state space, and that the transformations can be formally named and composed — is correct and productive. The operator vocabulary is stable and covers the actual design space without overlap.

The weakest point is the gap between the framework's conceptual power and the tooling that makes it usable in practice. The TEMPLATE.md is the only artifact a brewer interacts with at the moment of innovation; everything else is reference. That template needs to bifurcate into Layer 1 and Layer 2 variants, needs to enforce the hypothesis fields, and needs a brew day plan section.

The spec library at L5–L8 has meaningful gaps for commercially important styles (Belgian golden strong, saison, session IPA, New England IPA). These gaps prevent `fix` experiments from having a proper reference anchor, which propagates downstream into the entire derivation chain.

The system rewards continued use: the value of the NOVELTY_MAP grows with every log entry, and the derivation graph becomes more useful as the density of cross-references increases. But the incentive to use it at all — why this system rather than a spreadsheet — needs to be made visceral in the UI. That means visualizing the graph, showing what territory has and hasn't been explored, and surfacing the specific open cells adjacent to existing data where the next most valuable experiment lives. The system knows this; it just doesn't show it yet.
