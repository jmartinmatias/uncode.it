# Getting Started — Brewing Innovation System

**For:** New brewers joining the innovation program
**Time to read:** 15 minutes
**Before you brew:** Read this, then read the four documents linked in Step 3

---

## Why this system exists

Most brewery innovation works like this: someone has a good idea, brews it, tastes it, decides whether
to keep it or drop it, and moves on. What gets lost is the reasoning — why the idea was expected to
work, what specifically changed from the base recipe, whether the result confirmed or contradicted the
hypothesis, and what the right next step would have been. After two or three years of this, the brewery
has accumulated batches but not knowledge. The innovation program fixes that. It gives you a vocabulary
for describing what you changed (operators), a document format for recording what you expected and what
you got (derivation logs), and a protocol for making the tasting data comparable across sessions
(the tasting protocol). The result is a brewing program where experiments build on each other rather
than starting from scratch each time, and where the knowledge survives even when the brewer who ran
the original batch is no longer in the room.

---

## The 5-Step Workflow

### Step 1 — Observe

Something prompts the question. A gap in the lineup. A technique from another brewing tradition. A
batch that went wrong in an interesting way. A note in a prior log that said "try this next."

Write it in one sentence before doing anything else. If you cannot state it in one sentence, it is not
specific enough to act on yet.

**Example:** *"The standard Duvel recipe produces excellent phenolic spice from warm fermentation —
what would it taste like if we built the ester character at cold temperature the way ginjo sake does?"*

---

### Step 2 — Select an operator

An operator is a specific type of change applied to a base recipe or base experience. The system has
operators for swapping an ingredient (`substitute`), transferring a technique from another tradition
(`transpose`), testing provenance variation (`terroir`), designing the serving encounter (`unfold`),
and more.

Read `operators/SELECTION_GUIDE.md`. It describes every operator and the decision logic for choosing
between them. The most common mistake is choosing the wrong operator — using `substitute` when you
mean `transpose`, or using `terroir` when you mean `substitute`. The Selection Guide takes 10 minutes
and prevents that mistake.

**Example:** The ginjo question above is a `transpose` — you are transferring a specific technique
(cold fermentation ester development) from a source tradition (sake/L7) into a target style
(belgian-golden-strong/L8). It is not a `substitute` (you are not simply swapping yeast) because the
mechanism is the technique, not the ingredient change.

---

### Step 3 — Write the log

Open `logs/TEMPLATE.md`. Copy it. Fill in every field.

The Hypothesis section is the most important part. It has three required elements:

1. **The operator expression** — in canonical notation (see `NOTATION.md`): what operator, with what
   arguments, applied to what base.
2. **The mechanism** — why this should work, in terms of specific chemistry or process logic. "I think
   it will taste better" is not a mechanism.
3. **The expected delta** — what specific, measurable, or sensory change you expect from the base
   recipe. "Different" is not a delta. "Higher isoamyl acetate concentration, lower 4-vinyl guaiacol,
   FG 1.008–1.010" is a delta.

Fill in the failure mode. This forces you to think about what result would prove you wrong. It is also
the most useful thing in the log for the next person who tries this path.

Fill in the confound controls. Every variable that could affect the result that you are deliberately
holding constant. If you do not list them, you cannot attribute the result to your operator.

**Documents to read for this step, in order:**
1. `operators/SELECTION_GUIDE.md` — which operator to use
2. `logs/TEMPLATE.md` — what fields to fill in and why
3. `NOTATION.md` — how to write the operator expression in the Hypothesis section
4. `TASTING_PROTOCOL.md` — how to plan the sensory evaluation before brewing begins

---

### Step 4 — Brew

Follow the brew day plan in the log. Fill in the Brew Record as you go — not afterward. Numbers written
from memory after the fact are less accurate than numbers written at the time.

Record the actual values next to the targets. The delta between target and actual is part of the
result. If your pre-boil gravity came in 3 points low, that needs to be in the record — it affects
your interpretation of the final ABV and every sensory score that follows.

Fill in the Operator Notes section with anything unexpected. Not just problems — also things that went
better than expected, timing changes, equipment notes. This section is for inline observations recorded
at the moment, not for synthesis. Synthesis goes in Assessment.

---

### Step 5 — Evaluate

Read `TASTING_PROTOCOL.md` before conducting any sensory session. It specifies:

- How many tasters you need for which type of assessment
- The blind pour procedure (random codes, third-party pour, key revealed only after scoring)
- The 1–5 integer scoring scale and what each score means
- When triangle tests apply and what constitutes a significant result
- Which timepoints to evaluate at (day 0, week 2, week 4 for standard; extended arc for `age`/`unfold`)

After the session, fill in the Assessment section. State the delta from base in measurable or sensory
terms. Check the hypothesis evaluation boxes honestly. Assign an outcome label (dead end / variant /
significant / candidate). Write the Next section — at minimum, one concrete operator, one target spec
slug, and one parameter to change.

If you reached `confirmed` status (hypothesis evaluated by 3+ tasters including at least 1 independent,
over at least the 2-week and 4-week timepoints), the log is ready to feed into the promotion process.
See `PROMOTION_PROTOCOL.md`.

---

## Worked Example: The Duvel Standard → Novel Ginjo Chain

This is the actual chain currently in progress. Follow it to see how the five steps play out across
two connected logs.

### Log 1: `duvel-std-001` — establishing the reference

**Observe:** No documented, reproducible Belgian golden strong ale recipe existed in the house log.
Before applying any innovation operators to this style, a reference must exist.

**Select operator:** `fix` — the operator for establishing a reference batch. No delta intended. The
goal is a reproducible anchor that every future derivation departs from.

**Write the log:** `logs/duvel-standard/duvel-standard-001.md`. Hypothesis states:
`fix(style: belgian-golden-strong/L8, batch_id: BRW-2026-001)`. Expected delta: none — this is
the anchor. Failure mode: FG above 1.012 (insufficient attenuation).

**Brew:** BRW-2026-001. OG 1.072, FG 1.009, ABV 8.3%, bottle conditioned to 4.0 vol CO₂.

**Evaluate:** 5-taster blind panel at day 0. Overall score: 3 (young, undercarbonated — expected at
packaging). Status: `assessed`. Advancing to `confirmed` pending 4-week evaluation.

---

### Log 2: `duvel-novel-001` — the ginjo transposition

**Observe:** *(recorded in the prior log's Next section)* Once the standard batch is confirmed, apply
the ginjo cold-fermentation technique to ask what the beer becomes when ester character is built at
cold temperature.

**Select operator:** `transpose` — transferring a technique (ginjo cold fermentation) from a source
tradition (sake/L7) to a target style (belgian-golden-strong/L8). Not `substitute`, because the
variable is not just the yeast strain but the entire cold-fermentation metabolic mechanism.

**Write the log:** `logs/duvel-novel/duvel-novel-001.md`. Hypothesis states:
`transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)`.
Expected delta: higher ethyl ester concentration, absent phenolic spice, reduced fusel alcohol,
wine-forward aroma character. Two comparison vessels (WY3068 at 10°C; EC-1118 at 10°C).

**Brew:** BRW-2026-002 (not yet brewed — hypothesis is complete and ready for brew day).

**Evaluate:** Comparison evaluation against BRW-2026-001 (the confirmed standard). Triangle test
between each vessel and the standard. Panel of 5, blinded.

---

The chain is explicit. Log 2 builds on Log 1. The `prior_log: duvel-std-001` frontmatter in
`duvel-novel-001` makes the dependency parseable. Any future log that builds on the novel variant
will in turn reference `duvel-novel-001` — and the derivation graph grows.

---

## What NOT to Do

**1. Do not start with an experiment that has two variables changing at once.**
If you change both the yeast strain and the fermentation temperature, you cannot attribute the result
to either. The Changes table exists to force this discipline — if you have two rows in it that both
affect the same sensory dimension, split the experiment into two sequential logs.

**2. Do not fill in the Assessment section before brewing.**
The Hypothesis is written before brewing. The Assessment is written after tasting. They are different
sections for a reason. Pre-filling Assessment with expected outcomes produces confirmation bias, not
data.

**3. Do not use informal operator notation in the Hypothesis section.**
`trans(ginjo, sake, belgian)` is not parseable. `substitute(WY3787, WY3068)` is not in canonical form.
Read `NOTATION.md` before writing the Hypothesis. The named-argument form
`operator(param: value, param: source → target)` is the required syntax. It takes 5 minutes to learn
and 30 seconds to write correctly.

**4. Do not skip the tasting protocol.**
A single-taster, unblinded assessment is worth almost nothing as data. You already know what you brewed.
You already want it to be good. A five-taster blind panel run per the protocol produces a score you
can compare against every other log in the system. If you cannot assemble the panel, document the
deviation (`Tasting protocol: single-taster, unblinded`) per §9 of TASTING_PROTOCOL.md. At least the
data is honest.

**5. Do not start a new log without checking the prior log's Next section.**
The Next section of every completed log specifies what the right next step is, based on what the
experiment actually found. Ignoring it and starting a new experiment from scratch means the derivation
chain breaks. The system's value is cumulative. Each log should be a step forward from the last one,
not a fresh start.

---

## Reference Documents

| Document | When to use it |
|---|---|
| `operators/SELECTION_GUIDE.md` | Before writing a log — choose the right operator |
| `logs/TEMPLATE.md` | When writing a log — fill in every field |
| `NOTATION.md` | When writing the Hypothesis section — use canonical operator syntax |
| `TASTING_PROTOCOL.md` | Before any sensory session — panel size, scoring, blind procedure |
| `PROMOTION_PROTOCOL.md` | When a log reaches `confirmed` — how to promote to a new spec |
| `NOVELTY_MAP.md` | When deciding whether an experiment is genuinely new — check existing axes |
| `WORKFLOW.md` | When you want to understand the full cycle from observation to portfolio entry |
