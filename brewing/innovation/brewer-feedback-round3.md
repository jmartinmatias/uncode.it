# Brewer Feedback — Round 3 (Final)

**Date:** 2026-03-29
**Brewer:** house
**System version assessed:** post-round-2 improvements — notation, tasting protocol, TEMPLATE additions

---

## 1. Did the three-round iteration achieve its goal?

The stated goal entering this cycle was to produce a Duvel-style recipe with a full derivation stack: a
brew log, a brew day plan, a novel variant, and a novel product experience. That goal is met.

What exists now:

- `duvel-std-001` — a complete, brewed, assessed reference log for the house Belgian golden strong.
  Brew day plan is production-ready. Fermentation and packaging records are filled in. A 5-taster blind
  panel assessment is on record. Status: `assessed`, advancing to `confirmed` pending 4-week evaluation.

- `duvel-novel-001` — a complete hypothesis log for the ginjo cold-fermentation transposition. Recipe
  is identical to standard except yeast strain and fermentation temperature; confound controls are clean.
  Two comparison vessels (WY3068 and EC-1118). Not yet brewed — the hypothesis is detailed enough to brew
  directly from the log. Status: `hypothesis`.

- `duvel-terroir-001` — a complete hypothesis log for the Château Pilsen vs. Weyermann Barke malt
  provenance trial. Triangle test design specified. Not yet brewed. Status: `hypothesis`.

- `unfold-001-temperature-serve.md` — a Layer 2 encounter design log for the three-act temperature
  trajectory product experience. Not yet run — encounter preparation checklist is complete and ready
  to execute. Status: `hypothesis`.

The system generated everything it was asked to produce. The three-round iteration accomplished what
most tool-building projects fail to accomplish: it moved from a vocabulary ("operators") to a working
artifact (logs you can actually brew from). That is the real measure of success here.

---

## 2. State of the system as an innovation tool

**Is it ready to use?**

Yes, with one qualification. A brewer who reads `GETTING_STARTED.md` → `SELECTION_GUIDE.md` →
`TEMPLATE.md` → `NOTATION.md` → `TASTING_PROTOCOL.md` has everything needed to start a new derivation
chain from scratch. The tools are self-contained.

The qualification: the system is ready for new experiments in the Belgian golden strong style. It is
*not* yet ready to support a new style family without prior spec work. If a new brewer wanted to apply
the same operators to, say, a Czech pils derivation chain, they would need to write the equivalent of
`belgian-golden-strong/L8` first — a full L8 spec with recipe parameters, failure modes, and a Behavior
block. That work is not documented in SELECTION_GUIDE or TEMPLATE; it lives implicitly in the one
example spec that exists. The pattern is learnable from the example, but it should be explicit.

**What to tell a new brewer joining the program:**

1. Read the five documents in order (GETTING_STARTED → SELECTION_GUIDE → TEMPLATE → NOTATION →
   TASTING_PROTOCOL). Do not skip NOTATION or TASTING_PROTOCOL — both will save you rework.

2. Do not start with an `age` or `terroir` experiment on your first log. Start with `fix` (establish
   a reference) or `substitute` (one ingredient swap). The operators with longer feedback cycles
   (`age`, `terroir`) require a confirmed reference batch first, or the results are uninterpretable.

3. The system rewards specificity. Vague hypotheses produce uninterpretable results. If you cannot
   state the mechanism in one sentence and the expected delta in measurable terms, the hypothesis
   is not ready to log.

4. The tasting protocol is not optional. Fill in the panel size, blinding procedure, and benchmark
   comparison before you start any sensory evaluation session. This costs 15 minutes and makes every
   score you record comparable across logs.

---

## 3. What the final notation pass changed — and what remains inconsistent

**What changed:**

- `duvel-novel-001` Hypothesis: `trans(ginjo-cold-fermentation, sake, belgian-strong-ale)` → canonical
  `transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)`.
  This is not cosmetic. The old form was missing the `source` spec layer reference and the `target`
  spec slug — it was opaque to the derivation graph. The new form is parseable.

- `unfold-001` Hypothesis: `unfold(beer, temperature_trajectory: ...)` → `restrict ∘ unfold(beer:
  duvel-std-001, timeline: [...])`. The change makes two things explicit that were implicit: the
  composition with `restrict` (which encodes the fixed-format serving constraint), and the base beer
  reference (`duvel-std-001` rather than the generic `beer`).

- `unfold-001` Next section: `stage × unfold` → `stage ∘ unfold(...)`. Replaced the informal
  multiplication symbol with the canonical composition operator `∘`, and expanded to named-argument form.

**What remains inconsistent:**

- The `duvel-std-001` Hypothesis section uses plain prose to describe the fix mechanism rather than a
  canonical operator expression. A `fix` operator invocation should appear on the first line as:
  `fix(style: belgian-golden-strong/L8, batch_id: BRW-2026-001)`. This was not corrected in this pass
  because the task specified only the two files in the NOTATION.md legacy index. It should be corrected
  in the next maintenance pass.

- The `duvel-novel-001` body still uses informal inline operator calls in the Parameters section
  (`substitute(WY3787, WY3068 Weihenstephan Weizen)`). These appear inside prose descriptions rather
  than as formal Hypothesis expressions, and they use the pre-notation argument form (positional, not
  named). They are not in scope for the Hypothesis section fix and are not in the NOTATION.md legacy
  index, but a thorough notation audit would catch them.

- The `duvel-terroir-001` Hypothesis section was not audited in this round. It likely uses the same
  pre-notation argument forms present in the other round-1 logs.

**Bottom line:** The high-signal notation errors (the ones that affect parseability and graph linkage)
are fixed. The low-signal ones (prose uses of informal operator calls inside body paragraphs) remain.
These are worth a single dedicated pass but are not blocking.

---

## 4. Assessment of the tasting protocol — practical for a small brewery?

**The short answer is: yes for the core protocol; stretch for some requirements.**

**Practical elements:**

- The 1–5 integer scoring scale is the correct choice. Half-point scales produce inter-taster
  calibration debates that waste time. Integers force a judgment.

- The blind pour procedure (random 3-digit codes, third-party pour, key revealed only after scoring)
  is achievable at a small brewery. It requires one non-tasting person to pour and hold the key, which
  means coordinating four people for a five-taster panel. That is the real constraint — not the protocol
  itself, but finding five people on the same day.

- The triangle test significance table (ISO 4120:2021) is clean and unambiguous. Knowing that 4/5
  correct identifications is the threshold for significance at p < 0.05 is actionable. A brewer can
  run a triangle test with a dice roll for sample assignment and a timer. No lab required.

- The extended evaluation timepoints for `age` and `unfold` experiments are thorough. Month 1/3/6/12/18
  is the right arc for serious barrel or aging work. It does impose a commitment: once you open an age
  experiment, you are committing to returning to it six times over 18 months. Make sure the hypothesis
  justifies that arc before you start.

**Stretch elements:**

- The minimum 5-taster panel for triangle tests may be difficult to assemble consistently for a
  small-brewery program. The protocol correctly allows as few as 5, but assembling 5 calibrated tasters
  who are blind to the experimental design requires planning. Informal programs should accept that some
  triangle tests will run at 3 tasters (with correspondingly lower statistical power) and document
  the deviation per §9 of the protocol.

- "At least one independent panelist" for `confirmed` status is the right requirement. It prevents
  the brewer confirming their own beer. But finding one truly independent taster (unfamiliar with the
  recipe) for every confirmation panel requires outreach outside the house team. Small programs should
  build a recurring relationship with 2–3 external tasters rather than trying to find someone new
  for each confirmation.

**Overall verdict:** The tasting protocol is well-calibrated for a serious small-brewery program. It
asks for rigor that is achievable with planning. It would not survive contact with a production
schedule without a standing panel arrangement, but for an innovation program that runs 3–5 experiments
per year, it is appropriate.

---

## 5. Overall verdict on the system

**What the system is good for:**

The system is good for structured derivative innovation — taking a known, confirmed recipe and applying
a defined operator to change one variable while holding others constant. Its strength is the discipline
it imposes: the Changes table forces the experimenter to state exactly what changed and why; the
Hypothesis format forces the mechanism and expected delta to be articulated before brewing; the tasting
protocol makes the result data comparable across sessions. This is not how most small breweries
innovate (intuition → brew → taste → iterate without records). The system makes the alternative
legible and executable.

The system is also good for managing a derivation tree over time. The `prior_log` and `base_spec`
frontmatter fields mean that a year from now, when the program has 15 logs, a brewer can trace exactly
which batches descended from the house standard, which explored the ginjo technique, and which explored
malt provenance — without relying on memory.

**What its limit is:**

The system's limit is that it is strongest for Layer 1 (product) experiments and weakest for Layer 3–4
(experience and system) experiments. The `unfold` encounter design log demonstrates this: the log format
that works well for a recipe experiment sits awkwardly on a serving encounter design. The operator
algebra maps naturally to fermentation chemistry; it maps less naturally to front-of-house choreography,
pairing, or narrative design. The system can accommodate these with the right operators (`unfold`,
`stage`), but the documentation and worked examples are thin at those layers. A practitioner innovating
primarily at Layers 3–4 will find the system useful as scaffolding but will spend more time adapting
the template than using it.

**What the system should NOT try to do:**

1. It should not try to be a recipe management system. Recipes belong in brewing software (Brewtarget,
   Brewfather, BeerSmith). The innovation logs reference recipe parameters; they do not replace the
   recipe file. A log that contains a full grain bill and hop schedule (as duvel-std-001 does for the
   first brew) is reasonable — but the system should not become the canonical home for production
   recipes. If those recipes change for practical reasons (ingredient availability, scale), the log
   should not need to change.

2. It should not try to automate sensory evaluation. The 1–5 scale and panel requirements are
   deliberately human-centered. Adding a scoring app, sensor integration, or automated flavor
   description would undermine the thing the system does well: forcing the brewer to state a hypothesis,
   taste against it, and record whether they were right.

3. It should not try to cover every operator in a single pass. The current vocabulary (fix, substitute,
   transpose, terroir, age, dilute, unfold, scale, partition) is already broad enough that several
   operators have no example logs. A system with 12 operators and 4 logs is less useful than a system
   with 4 operators and 12 logs. Depth beats breadth here.

---

## 6. Three most valuable next actions

**1. Brew `duvel-novel-001` (BRW-2026-002).** The ginjo cold-fermentation transposition is the most
intellectually interesting hypothesis in the current log set, and it has been documented to the point
of being brewable. The system has done everything it can do until there is tasting data. This action
does not require any more document work — it requires a brew day.

**2. Run the `unfold-001` encounter session.** Set up the three-act temperature trajectory tasting with
5–8 guests. The encounter design is complete and the base beer (duvel-std-001) will be available once
the 4-week conditioning period ends. This is the only Layer 2 experiment in the current pipeline. The
result will either confirm that the temperature trajectory is a viable product design and open the `fix`
path to an L2 encounter spec, or reveal that the yeast character in this recipe is too subtle to carry
the concept — which is also a valuable result.

**3. Write `ale/L5` and `belgian-complexity` as stub specs.** These are referenced in the
`belgian-golden-strong/L8` Interactions section and the `duvel-std-001` derivation chain. They are
broken links. Even a 10-line stub (Behavior block, placeholder for Recipe Parameters, note "in
development") makes the derivation graph navigable. This is desk work, not brew work, and it takes
one hour. The payoff is that any future brewer reading the L8 spec can understand where it sits in
the larger ale taxonomy rather than hitting a dead end.

---

## Closing note

Three rounds of iteration on a brewing innovation system is an unusual thing to document. The first
round produced a vocabulary. The second round produced an anchor recipe and the infrastructure to
derive from it. The third round closed the notation gaps, added the first completed tasting assessment,
and produced two documents (this one, and GETTING_STARTED.md) that make the system accessible to
someone who was not present for the iteration process.

The system is not finished. No innovation system is. But it is past the point where the documentation
work is ahead of the brewing work. The next log that advances the system is a brew log, not a framework
document. That is the right state for this kind of tool to be in.
