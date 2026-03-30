# Brewer Feedback — Round 2

**Date:** 2026-03-29
**Brewer:** house
**System version assessed:** post-round-1 improvements

---

## 1. Did the round-1 improvements land?

Largely yes. The five changes promised after round 1 were all delivered and all improve the system in
material ways. None were cosmetic. That said, the improvements expose the next layer of gaps more
clearly than they close the previous ones — which is the expected shape of a healthy iteration cycle.

---

## 2. The `belgian-golden-strong/L8` spec: anchor quality assessment

**What it fixes:** Round 1's core complaint was that `belgian-strong-ale` as a `base_spec` slug was
doing no work — it resolved to nothing, provided no recipe parameters, and gave the derivation logs no
ground to stand on. The new `belgian-golden-strong/L8` spec is the most substantive improvement in
this round. It does real work:

- The Recipe Parameters table (OG, FG, ABV, IBU, SRM, CO₂, mash temp, pitch temp, cold conditioning)
  gives every derivation log a concrete set of values to depart from. Before this existed, the Changes
  table in `duvel-novel-001` was comparing to an implicit baseline that no reader could verify.
- The Failure Modes section (residual sweetness, haze, fusel heat, phenol overload, under-carbonation)
  is directly usable in log writing — it maps exactly to what an experimenter records in Operator Notes
  and Hypothesis evaluation. The round-1 logs had no equivalent reference.
- The Behavior block (formal `Given / Apply / Yield` syntax) is the right abstraction level for a
  Level 8 spec. It is not a recipe; it is a generative pattern. The derivation logs are recipe-level;
  the spec is pattern-level. The distinction is now clean.

**What it still lacks:**

- No `SRM equivalents` reference. The spec says 2–4 SRM and "must be pale gold or golden" but gives
  no visual reference point. A brewer who has never made a Belgian golden strong needs a color
  comparison (e.g., "Duvel in the glass = 3 SRM = lighter than a golden lager"). Minor, but useful
  for new practitioners.
- No section on `Variants and derived styles`. The spec mentions Duvel Barrel Aged and Delirium Tremens
  but does not formalize them as named derivations. A `## Derived styles` section listing confirmed
  named variants (with log IDs) would make the spec a genuine node in the derivation graph rather
  than a terminal leaf.
- The `Interactions` section references `ale/L5` and `belgian-complexity` but these specs do not yet
  exist as navigable documents. A reader following the `ale → belgian-complexity → belgian-golden-strong`
  lineage hits a dead end at the first hop. The interaction links are correct in intent but non-functional
  in practice until `ale/L5` and `belgian-complexity` are written.

---

## 3. New operators: `age`, `dilute`, `terroir`

**`terroir`** — the most immediately useful of the three. The operator definition is clean: it correctly
separates provenance variation from variety substitution, which is a conceptual distinction the system
needed. The composition guidance (`terroir` + `fix`, `terroir` + `partition`) maps directly to how
provenance experiments are actually designed. The failure modes section (supply chain instability,
vintage variation swamping signal) shows real-world brewing knowledge. In practice, the `terroir` operator
integrates into the Changes table syntax without friction — the column structure "Base value / Provenance
A / Provenance B / Reason" reads naturally. The one missing note: the operator definition does not address
what to do when provenance is not guaranteed by the supplier (e.g., a maltster that sources barley from
multiple farms and blends). The current failure modes mention it but only as a caution, not a procedure
for verifying single-origin before committing to the design.

**`age`** — useful in principle, not yet tested in any log. The critical question for `age` is how it
interacts with the sensory evaluation timepoints in the log template. The current template has 3 timepoints
(packaging day 0, 2 weeks, 4 weeks); `age` experiments typically require 6–12+ month evaluation arcs.
The template does not accommodate this natively — it has a note ("Add further timepoints if the hypothesis
involves aging") but this is insufficient for `age` experiments where the primary result may be at month 9.
An `age`-specific evaluation table with appropriate timepoints (month 1, 3, 6, 12, 18) would be worth
adding to the operator spec or as a recommended template extension.

**`dilute`** — the least intuitively applicable of the three to a Belgian golden strong program, but
genuinely useful for the system as a whole. The ABV management use case is clear (e.g., producing a
session-strength version of a high-gravity anchor). The risk the operator definition should address
more explicitly: dilution after fermentation is complete produces a calculable ABV reduction but also
dilutes every dissolved compound including hop isomers (bitterness perception drops), yeast-derived
esters, and mineral profile. A dilution ratio that reduces ABV by 1.5% may reduce perceived bitterness
by enough to drop below the style floor. The operator spec should include a worked dilution calculation
showing IBU, ester concentration, and mineral concentration after dilution, not just ABV arithmetic.

**Summary:** All three operators are real additions to the vocabulary. `terroir` is production-ready.
`age` needs a timeline extension in the evaluation template. `dilute` needs a fuller worked example.

---

## 4. TEMPLATE.md improvements: `## Brew Day Plan` and `## Next` convention

**`## Brew Day Plan`:** Works well in practice. The checklist format is the right format for brew day
documentation — sequential, binary, and easy to use under time pressure. The optional/omit guidance
("Optional — use for first brews; omit for process variation experiments on known recipes") is
appropriately calibrated. In the `unfold-001` L2 example, the Brew Day Plan is correctly limited to
encounter preparation rather than the full recipe procedure (which is cross-referenced to `duvel-std-001`)
— this shows the template being used intelligently rather than mechanically, which is a good sign.

One gap: the template's brew day checklist ends with "Add additional steps as needed" but does not
include a standard `## Fermentation monitoring` sub-checklist. Most of the variability in complex ales
like Belgian golden strong is in the fermentation phase, not the brew day. The checklist should extend
through cold conditioning and packaging as a single continuous checklist, which is how `duvel-std-001`
already implements it. The template should reflect the pattern the logs are already using.

**`## Next` convention:** The new structured format (Operator / Target spec / Parameter / Why) is a
significant improvement over round 1's freeform "here are some ideas" paragraphs. It does three things
the old format didn't: it forces specificity about the operator (not just "try X"), it requires a
target spec slug (not just a style name), and it requires a stated reason for the next step (not just
a description). In practice, the format works well for primary and secondary paths. One weakness:
the convention does not have a place for `priority` or `dependency`. If a log has three Next entries
(primary, secondary, dead-end alternative) there is no way to signal which one should execute next
or which depends on which. A `depends_on:` field in the Next section would help the app's graph view
know which edges are sequential and which are parallel.

---

## 5. Gaps that remain after round 2

### Gap 1: Derivation graph is not yet navigable in text
The `prior_log` frontmatter field exists, and `base_spec` is now correct. But the graph from
`belgian-golden-strong/L8 → duvel-std-001 → duvel-novel-001 → duvel-terroir-001` is implicit in the
frontmatter, not explicit in the UI or in any summary document. A human reading these logs must trace
the chain manually. The app's Kanban | Graph toggle presumably addresses this at the UI level — but
it is not clear whether the graph edges are computed from `prior_log` and `base_spec` fields or require
manual entry. This should be clarified and any required frontmatter additions documented.

### Gap 2: No spec-level "confirmed recipe" field
The L8 spec describes the style; `duvel-std-001` describes the house recipe. But there is no mechanism
to record that `duvel-std-001` is the confirmed house implementation of `belgian-golden-strong/L8`. When
a taster confirms the standard recipe achieves its targets, that confirmation should propagate back to
the spec as a linked, confirmed instantiation. Currently the spec and the logs are parallel documents
with no formal link from spec → confirmed implementation log.

### Gap 3: Tasting panel protocol is undefined
Three logs now require triangle test evaluations (`duvel-terroir-001` explicitly; `duvel-novel-001`
implicitly via sensory comparison). The system has no standard for how tastings are conducted — how
many tasters, what the blind protocol is, what constitutes a significant result. This is not academic
precision; without it, the sensory evaluation rows in the Result tables will be filled with inconsistent
single-taster subjective notes that cannot be compared across logs. A one-page tasting protocol
document (minimum panel size, blind pour procedure, significance threshold for triangle tests) would
make the sensory data in every log comparable.

### Gap 4: No batch numbering or lot tracking convention
`duvel-std-001` is a log document, not a batch identifier. When the recipe is brewed for the second
time (confirmation batch), should that be `duvel-std-002` (a new log) or `duvel-std-001` updated with
a second Brew Record? The system has no convention for this. For scientific reproducibility, each
physical batch should have a unique identifier distinct from the log ID. A `batch_id` frontmatter field
(separate from the log `id`) would allow the logs to track multiple physical batches under a single
experimental hypothesis.

### Gap 5: Operator composition notation is inconsistent
`duvel-novel-001` uses `trans(ginjo-cold-fermentation, sake, belgian-strong-ale)` in the Hypothesis.
`unfold-001` uses `unfold(beer, temperature_trajectory: 4°C → 8°C → 14°C)`. The TEMPLATE.md Next
convention uses `substitute(yeast, WY3787 → WY1214)`. Three different syntaxes are in use across
three files. The algebra needs a canonical notation convention documented once and applied consistently
— both for human readability and for any future parser that might extract operator calls from logs.

---

## 6. Round 3 priorities

**Priority 1 — Tasting protocol document.** Without this, the Result sections of every brewed log
will accumulate subjective noise rather than data. This should be the first deliverable of round 3.
Estimated scope: one markdown document, two pages maximum.

**Priority 2 — Canonical operator notation.** Define one syntax. The function-call form
`operator(arg1: value, arg2: value → value)` is the most readable and is already in use in several
places. Document it formally in the operator library README or in a dedicated `NOTATION.md`. Apply
consistently to all existing logs.

**Priority 3 — `## Derived styles` section in the L8 spec.** Add a section listing named variants
and log IDs. This turns the spec into a navigable hub rather than a terminal document. Estimated
scope: 5–8 lines added to `belgian-golden-strong/spec.md`.

**Priority 4 — `batch_id` frontmatter field.** Add to TEMPLATE.md. Low implementation cost, high
long-term value for tracking physical batches vs. experimental hypotheses.

**Priority 5 — `unfold` and `age` template extensions.** The current sensory evaluation table (day 0
/ 2 weeks / 4 weeks) is insufficient for aging experiments. Document a recommended table extension
with longer timepoints and link to it from the `age` and `unfold` operator specs.

**Priority 6 (stretch) — Cross-spec interaction links.** The `ale/L5` and `belgian-complexity`
references in the L8 spec's Interactions section should resolve to actual documents. Even stub-level
specs are better than broken links. If these are not scheduled for round 3, mark the interaction
references as `[stub]` so readers know they are not yet navigable.

---

## Summary

Round 2 is a meaningful step forward. The `belgian-golden-strong/L8` spec is the single most
important improvement and it does what it promises: it gives every derivation log a concrete anchor.
The new operators expand the vocabulary usefully, especially `terroir`. The template improvements
(Brew Day Plan, structured Next) work in practice — the logs written against them are noticeably
more rigorous than the round-1 logs. The remaining gaps (tasting protocol, notation consistency,
batch tracking, spec-to-log linkage) are the kind of gaps that appear after structure is in place
and actual use reveals what is still missing. That is exactly where the system should be at the
end of round 2.
