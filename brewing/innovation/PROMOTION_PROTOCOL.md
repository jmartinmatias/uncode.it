# Promotion Protocol

## What This Is

The promotion protocol defines when and how a derivation result becomes a new or updated spec in the library.
It closes the loop between exploration and production: exploration generates candidates; the protocol
determines which candidates are accepted and how they are integrated.

---

## The Promotion Decision

A derivation result is assessed as one of four outcomes (see `WORKFLOW.md` Step 7). Only `significant` and
`candidate` outcomes enter the promotion pipeline.

| Derivation outcome | Promotion eligible | Action |
|---|---|---|
| Dead end | No | Archive record; note findings in `next` |
| Variant | Optional | May update existing spec parameters; does not create new spec |
| Significant | Yes | Confirm × 2, then promote |
| Candidate | Yes | Confirm × 2, then promote as new spec |

---

## Stage 1 — Confirmation Threshold

Before promotion, a result must be confirmed on at least **2 additional independent batches** after the
original derivation batch. Three batches total (original + 2 confirmations) is the minimum for a
`significant` or `candidate` result.

**What counts as an independent confirmation:**
- Different brew day
- Same recipe and parameters as the derivation batch
- Yeast from a different generation or a fresh pitch (not harvested from the derivation batch)
- Assessed by the same sensory method as the original

**Confirmation threshold:**
The confirmation batches must produce results within the following bounds of the original derivation result:

| Metric | Acceptable range |
|---|---|
| OG | ±0.002 SG |
| FG | ±0.002 SG |
| IBU (calculated) | ±3 IBU |
| Sensory score on key dimension | ±0.5 point (1–5 scale) |
| ABV | ±0.2% |

If any confirmation batch falls outside these bounds, investigate the cause before proceeding. Inconsistency
between batches is not a rejection, but it requires diagnosis: is the recipe under-specified (missing a
process parameter), or is there a confound?

---

## Stage 2 — Significance Threshold

A `significant` result must demonstrate a delta from the base that meets at least one of:

**Measurable delta:**
- Sensory score change of ≥0.8 on a key quality dimension (1–5 scale) vs. the base spec
- Measurable parameter difference outside normal batch variation (SRM ±1.5, pH ±0.2, attenuation ±5%)

**Style novelty:**
- The result is not covered by any existing spec in the library
- A trained panel can distinguish it from all existing L5–L7 spec archetypes in a triangle test

**Commercial or educational value (at least one):**
- Addresses a documented production problem (e.g., extends freshness window, reduces process time, improves consistency)
- Introduces a technique not currently in the brewery's repertoire
- Produces a product with distinct market positioning from current portfolio

If none of these thresholds are met, the result is reclassified as `variant` (may update existing spec but
does not create a new one) or `dead end`.

---

## Stage 3 — What Gets Written

### Updating an existing spec
When the result refines or extends an existing spec without creating a new category:
- Update the relevant `Properties`, `Behavior`, or `Failure Modes` section
- Increment the spec's version or add a `derivation_note` section citing the derivation log ID
- Example: a `fix` series that documents mash temperature effects on a specific grain bill updates
  the `mash-structure/L2` or `fermentation-profile/L2` spec

### Creating a new spec
When the result produces something no existing spec covers:
- Write the new spec using the standard format (frontmatter + all sections)
- The `level` and `type` must be explicitly argued: which L-level does this belong to and why?
- The `uncode_analog` must not collide with any existing spec at the same L-level
- Cite the derivation log IDs in a `derivation_origin` field in the frontmatter

### Updating the Novelty Map
After any confirmed promotion (new or updated spec):
- Update `NOVELTY_MAP.md` to mark the relevant operator × spec cell as `explored`
- Add the derivation log ID as the reference

---

## Stage 4 — Review

Before merging a new or updated spec, a review is required. The reviewer should not be the same person
who ran the derivation experiment.

**Review checklist:**

- [ ] The 3-batch minimum confirmation requirement is met
- [ ] All three batch records are in `logs/` with complete documentation
- [ ] The significance threshold is met (which criterion?)
- [ ] The spec format is complete (all sections present)
- [ ] If a new spec: the L-level assignment is justified
- [ ] If a new spec: no `uncode_analog` collision at the same level
- [ ] The `NOVELTY_MAP.md` update is included

**Review outcome:**
- **Accept:** spec is merged; novelty map updated; derivation records archived
- **Revise:** specific issues noted; author revises and resubmits
- **Reject:** significant threshold not met; reclassify as variant; no new spec created

---

## Promotion Timeline

Typical timeline from `significant` outcome to merged spec:

```
Week 0: derivation batch assessed as significant
Week 1–3: confirmation batch 1 brewed and assessed
Week 3–5: confirmation batch 2 brewed and assessed
Week 5–6: spec draft written
Week 6–7: review
Week 7: merge or revise
Total: 6–8 weeks from initial assessment to merged spec
```

For `candidate` outcomes (genuinely new style or technique), allow 8–10 weeks because the spec writing
requires more work and the review is more thorough.

---

## Variant Path (no new spec)

If the outcome is `variant`, the result improves the brewery's practice without requiring a new spec.
The promotion action is:

1. Document the refined parameters in the relevant recipe's working document
2. Note the derivation log ID as the source of the parameter change
3. Optionally: add a `brewer_note` or `derivation_note` to the relevant spec if the variant finding is
   generally applicable (not recipe-specific)

No review required for variant updates. No novelty map update required.

---

## The Dead End Archive

Dead ends are not failures — they are ruled-out hypotheses that save future experiments from repeating
the same question. The dead end record must contain:

- The specific falsification: what happened instead of the prediction
- The failure mode that was triggered (or the lack of any detectable delta)
- The `next` note: what a future experimenter would need to change to produce a different result

Dead end records are retained permanently. The `next` fields of dead end records are the most valuable
input to the Novelty Map — they mark territory as explored and point toward open territory.

---

## Quick Reference

```
1. Outcome labeled significant or candidate?
2. Run 2 confirmation batches (same parameters; different yeast generation/pitch)
3. All 3 batches within confirmation threshold bounds?
   → No: diagnose inconsistency; specify missing parameter
   → Yes: proceed
4. Does result meet significance threshold (measurable delta + commercial or educational value)?
   → No: reclassify to variant or dead end
   → Yes: proceed
5. Write spec (new or updated)
6. Review (different person than experimenter)
7. Merge spec; update NOVELTY_MAP.md; archive derivation records
```
