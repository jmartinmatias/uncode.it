# Guided Brew Path — Content Blueprint

**For:** A complete beginner to the Brewing Innovation Algebra system who wants to brew their first documented batch.
**Prerequisite brewing knowledge:** You can mash, lauter, boil, and ferment. You know what OG, FG, IBU, and SRM mean.
**What you'll have at the end:** A complete experiment log with a real hypothesis, ready for brew day.

---

## How to Read This Document

This is the content blueprint for the Guided Brew Path wizard. Each step shows the question on screen, the reasoning behind it, the choices the brewer makes, and how the answer flows forward. Every step includes a worked example tracing the Duvel → ginjo transposition chain — the actual experiment currently running in this system — so you always have a concrete picture of where you're headed.

---

## Step 1: Choose Your Anchor Style

### The question you're answering
**What family of beer are you making?**

### Why it matters
The L5 family is the system's highest-level category. It tells you which biological mechanism is running your fermentation — top-fermenting yeast, bottom-fermenting yeast, spontaneous microflora, koji mold, or something else entirely. Before you can pick a specific style, a technique, or an operator, the system needs to know which universe you're working in. Choosing the wrong family at this stage doesn't just misfile your work; it means the spec parameters you get in Step 5 will be calibrated for the wrong biology.

Every option below is a real L5 spec in the library with its own properties, failure modes, and composition logic. The family choice isn't just a label — it's the root of the derivation tree your log will hang from.

### The options

| Slug | Full title | What makes it distinct |
|---|---|---|
| `ale` | Ale — L5 Brewing Primitive | Warm fermentation (15–24°C), S. cerevisiae, the broadest family; covers IPA, Belgian strong, stout, saison, porter, hefeweizen |
| `lager` | Lager — L5 Brewing Primitive | Cold fermentation (5–12°C), S. pastorianus, clean malt-forward character; pilsner, helles, märzen, bock |
| `sour` | Sour — L5 Brewing Primitive | Lactic acid bacteria as primary or co-primary organism; berliner weisse, gose, kettle sour, flanders red |
| `wild-ale` | Wild Ale — L5 Brewing Primitive | Spontaneous or open-vessel inoculation; Brettanomyces, Pediococcus; lambic, gueuze, coolship ales |
| `sake` | Sake — L5 Brewing Family | Koji mold (Aspergillus oryzae) provides saccharification in parallel with Saccharomyces fermentation; ginjo, junmai, namazake |
| `mead` | Mead — L5 Brewing Primitive | Honey as primary fermentable; traditional, melomel, cyser |
| `wheat` | (see `ale/L5` with wheat malt adjunct) | Wheat as ≥30% of grist, typically in ale fermentation |

> **For the beginner path, the most common choice is `ale`.** It has the most complete L7/L8 coverage in the library, the broadest style range, and the most worked examples.

### What happens next
Your L5 choice filters the L7 tradition list and L8 evolution list in Step 2. If you choose `ale`, you'll see Belgian, British, American, and monastic traditions. If you choose `lager`, you'll see Czech and German traditions. The system only shows you styles that descend from the family you chose.

### Worked example
> "I'm making an ale. Belgian ale, specifically — I want something golden, strong, with pronounced yeast character. The complex-ester tradition, not the hop-forward one."

**Selection:** `ale`

---

## Step 2: Choose Your Style Target

### The question you're answering
**What specific style within that family are you targeting?**

### Why it matters
This step sets your recipe anchor. The L7 entry captures a brewing tradition — the cultural, historical, and process context your beer belongs to. The L8 entry captures a specific style evolution within that tradition — a concrete, parameterized target with OG ranges, yeast expectations, and known failure modes. When you pick an L8 spec, you're picking something the library knows in detail: the Recipe Parameters table in that spec becomes the starting point for your recipe in Step 5.

The distinction between L7 and L8 matters here: L7 is the tradition (Belgian Complexity, its philosophy and techniques), L8 is the specific evolved form (Belgian Golden Strong, with Duvel as the founding instance, OG 1.068–1.082, ADF 80–85%). You can write a log anchored at L7 if you're exploring a tradition broadly, but if there's a relevant L8 spec, prefer it — the parameters are richer.

For `ale`, the relevant L7 traditions are:

| Slug | Full title | What it represents |
|---|---|---|
| `belgian-complexity` | Belgian Complexity — L7 | Multi-strain fermentation, abbey/farmhouse tradition, candi sugar, ester/phenol complexity |
| `british-real-ale` | British Real Ale — L7 | Cask conditioning, bitterness-forward, low carbonation, malt character |
| `american-craft` | American Craft — L7 | Hop-forward innovation, IPA, porter/stout renaissance, the homebrewing-to-commercial arc |
| `monastic-tradition` | Monastic Tradition — L7 | Trappist and abbey ales; dubbel, tripel, quadrupel; high ABV, bottle conditioning |
| `nordic-farmhouse` | Nordic Farmhouse — L7 | Kveik, juniper, raw ale; pre-industrial farmhouse tradition; high fermentation temperature |

For `ale` brewers, the relevant L8 evolutions are:

| Slug | Full title | Style description |
|---|---|---|
| `belgian-golden-strong` | Belgian Golden Strong — L8 | Pale, dry, 8–9.5% ABV; Duvel as canonical instance; phenol-ester yeast complexity behind a pilsner-like appearance |
| `hazy-ipa` | Hazy IPA — L8 | Biotransformation-forward; soft mouthfeel; NEIPA; hop-thiol and fruity ester character without clarity |
| `hop-revolution` | Hop Revolution — L8 | The American IPA tradition and its structural innovation; bitterness as primary value, later aroma |
| `fermentation-revival` | Fermentation Revival — L8 | Kveik and farmhouse yeast resurgence; identity through fermentation organism rather than hop or malt character |

> **How to pick:** If you know the exact style (Belgian golden strong, hazy IPA, hefeweizen), find its L8 or L7 home and anchor there. If you're working in a tradition but haven't settled on a specific style, anchor at L7 and the recipe scaffold in Step 5 will use the tradition's general parameters.

### What happens next
Your L7/L8 choice becomes the `base_spec` field in your log's frontmatter. It links your experiment to the derivation tree. In Step 5, if you chose an L8 spec, its Recipe Parameters table populates the base recipe directly.

### Worked example
> "I want the Belgian golden strong. That's the Duvel style — very pale, very dry, high ABV, yeast esters and phenol, 4 volumes of CO₂. I'm not trying to make a saison or a dubbel. The specific target is `belgian-golden-strong/L8`."

**Selection:** `belgian-golden-strong` (L8, within `belgian-complexity/L7`, within `ale/L5`)

---

## Step 3: Choose Your Intention

### The question you're answering
**Are you reproducing a known style faithfully, or are you doing something new?**

### Why it matters
This is the most important decision in the wizard. The answer determines which operator you use — and the operator is the engine of the entire log. Getting this wrong produces a log that misdescribes your experiment, which means the hypothesis, the expected delta, and the confound controls will all point at the wrong thing.

The system has three primary beginner paths:

**Path A — Reproduce faithfully** (`fix`): You want to brew the style as defined, establish a reference batch, and understand what the base recipe produces before changing anything. This is the right starting point if you've never brewed this style before, or if you want to build a house reference standard. The `fix` operator is not boring — it's the foundation everything else stands on. The Duvel chain started here.

**Path B — Substitute one ingredient** (`substitute`): You want to swap one element of the base recipe for another that performs the same structural role. Replace WY3787 with WY1388. Replace Styrian Goldings with Hallertau Mittelfrüh. Replace Weyermann Pilsner malt with Château Pilsen. The original element is gone; the replacement takes its place. Use this path when you have a specific ingredient question.

**Path C — Apply a technique from another domain** (`transpose`): You want to lift a technique that exists somewhere — in wine, sake, cider, another beer tradition — and apply it to your target style, where it has never been used. The technique's mechanism is the variable, not just the ingredient. Use this path when you're asking "what would this style become if it were made the way *that* tradition makes things?"

There are other operators (see `SELECTION_GUIDE.md` for the full list), but for a first brew in this system, one of these three covers almost every starting case.

> **Key disambiguation — `substitute` vs. `transpose`:** If you're swapping yeast strains because you prefer a different strain's flavor, that's `substitute`. If you're using a different yeast *at a completely different temperature and process* because you're importing a technique from another tradition, that's `transpose`. The difference is whether you're changing an ingredient or changing a method.

### The options

| Choice | Operator | When to use it |
|---|---|---|
| Reproduce the style faithfully | `fix` | First brew of this style; establishing a house reference; learning what the base recipe produces |
| Swap one ingredient | `substitute` | You have a specific ingredient question; the base recipe structure stays the same |
| Import a technique from another tradition | `transpose` | You want to know what this style becomes when made using a method from wine, sake, cider, another beer tradition |

### What happens next
- If you choose `fix`: Step 4 asks you to define what "faithful reproduction" means — which parameters you're holding constant and what constitutes a success vs. failure.
- If you choose `substitute`: Step 4 asks you to name the original element, the replacement, and why you expect the replacement to behave differently.
- If you choose `transpose`: Step 4 asks you to name the source technique, the source domain, and the mechanism you believe will survive the crossing.

### Worked example
> "I've read about ginjo sake — the cold-fermentation technique that produces those extraordinary clean fruit esters at 8–12°C. Belgian golden strong also produces its character through fermentation — warm fermentation with WY3787. My question is: what happens if I apply the ginjo cold-fermentation method to a Belgian golden strong wort? Not just swap the yeast. The whole method: pitch cold, hold cold, slow fermentation, let the ethyl esters develop under metabolic stress. That's not a substitution — that's a technique from a different tradition."

**Selection:** `transpose`

---

## Step 4: Define Your Experiment

### The question you're answering
**What exactly are you testing, and how will you know if it worked?**

### Why it matters
The Hypothesis section is the most important part of the entire log. Everything that comes after — the brew day plan, the sensory evaluation, the assessment — is the result of executing on this prediction and measuring whether it was right. A weak hypothesis produces a log that can't tell you anything. A specific hypothesis produces a log that teaches you something even if the experiment fails.

The hypothesis has three required fields. Here's what goes in each one, with guidance based on which operator you chose:

---

**Field 1: Mechanism**

*Why should this work? The specific chemical or process reason, not the intuition.*

This is the hardest field to fill in correctly. "I think it will taste better" is not a mechanism. The mechanism must describe a specific process: what biological pathway, what chemical reaction, what enzymatic sequence, what physical change you believe the operator is engaging.

**For `fix`:** The mechanism describes what the base recipe is expected to produce and why. Example: "A 63°C mash with WY3787 fermented warm will produce high attenuation (ADF 80–85%) through beta-amylase-optimized saccharification and will generate characteristic pear/apple esters from the yeast's ester-synthesis pathways at 18–22°C."

**For `substitute`:** The mechanism describes what the replacement element contributes differently, and why. Example: "Replacing WY3787 with WY1388 should shift the ester profile toward more banana/fruity notes (higher isoamyl acetate) and reduce phenolic spice (4-vinyl guaiacol) because WY1388 has lower POF+ expression at equivalent fermentation temperatures."

**For `transpose`:** The mechanism describes why the source technique works in its native domain, and why that same mechanism should survive in the target domain. This is the most demanding version of the field. Example: "Ginjo cold fermentation works because at 8–12°C, S. cerevisiae's acyl-CoA ester synthesis rates outpace enzymatic ester hydrolysis, producing elevated ethyl ester concentrations. This mechanism does not depend on the substrate being rice — it depends on the yeast, the temperature, and the fermentation timeline. Applied to a Belgian golden strong wort with a cold-tolerant yeast at 10°C, the same metabolic stress conditions should produce a clean ethyl ester profile: elevated ethyl caproate and ethyl caprylate, absent or greatly reduced 4-vinyl guaiacol."

---

**Field 2: Expected Delta**

*What specific, measurable, or sensory change do you expect from the base recipe?*

"Different" is not a delta. "Bigger" is not a delta. A delta is precise enough that a blind taster could evaluate it without knowing the hypothesis.

For your first batch using `fix`, the expected delta is zero — you're establishing the anchor, and any deviation from the style's known parameters is the failure mode. For `substitute` and `transpose`, the delta is the specific sensory or measurable change you predict.

> **Canonical notation format** (from `NOTATION.md`):
> ```
> operator(parameter: value, parameter: source → target)
> ```
> Example: `transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)`
> Example: `fix(style: belgian-golden-strong/L8, batch_id: BRW-2026-001)`
> Example: `substitute(yeast: WY3787 → WY1388, temp: 18→22°C, constant)`

---

**Field 3: Failure Mode**

*What result would prove your hypothesis wrong?*

This is not a list of things that could go wrong on brew day. A stuck sparge is not a failure mode — it's an execution problem. A failure mode is a specific outcome that would demonstrate the hypothesis was incorrect.

For `fix`: FG above 1.012 (underattenuation — the yeast didn't do what the mechanism predicted). For `substitute`: The replacement produces the same sensory profile as the original (the substitution has no detectable effect). For `transpose`: Insufficient attenuation at cold temperature (the yeast couldn't perform the mechanism in the new domain), or ester overwhelm (the technique produced an imbalanced result that reads as a defect rather than a new character).

---

**Hint table by operator**

| Field | `fix` hint | `substitute` hint | `transpose` hint |
|---|---|---|---|
| Mechanism | State what the base recipe produces and why (mash temp → fermentability, yeast strain → ester profile) | State what the replacement contributes that the original doesn't, and the specific chemical pathway | State how the source technique works in its domain, and why the same mechanism survives the domain transfer |
| Expected delta | "No delta" — you're anchoring; or state the style parameters you expect to hit | Name the specific compound, sensory dimension, or measurement that changes | Name the specific ester/compound shift; describe the aroma character change |
| Failure mode | FG above target range; off-flavors from fermentation stress | The replacement produces the same sensory profile (no measurable difference) | Attenuation failure in new domain; or ester character reads as defect rather than novel profile |

### What happens next
A complete Hypothesis section — with canonical notation, mechanism, delta, and failure mode — is sufficient to open a log and schedule a brew day. Step 5 assembles the full recipe around your base spec and your operator.

### Worked example
**Operator notation:**
```
transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)
```

**Mechanism:**
At 8–12°C, S. cerevisiae's acyl-CoA ester synthesis outpaces enzymatic ester hydrolysis, producing elevated ethyl ester concentrations (ethyl caproate: apple/wine; ethyl caprylate: pear/floral). Ginjo sake achieves its characteristic clean fruity aroma — ginjo-ka — through this exact pathway. The mechanism is substrate-independent; it requires cold temperature and a cold-tolerant high-ester yeast. Applied to Belgian golden strong wort (OG 1.073, Pilsner malt base, Saaz-bittered), the same pathway should produce a clean ethyl ester profile with reduced 4-vinyl guaiacol (phenolic spice), because the phenol-producing POF+ pathways are thermally suppressed at 10°C. The transposition requires a concurrent yeast substitution: WY3787 (optimized for warm fermentation) is replaced by WY3068 (Weihenstephan Weizen, cold-tolerant, high ester production at cold temperatures), with EC-1118 (wine yeast) in a comparison vessel.

**Expected delta from `duvel-std-001`:**
- Phenolic/spicy character (4-vinyl guaiacol): significantly reduced or absent in both vessels
- Isoamyl acetate (banana/pear): elevated in WY3068 vessel at cold temperature
- Ethyl caproate / ethyl caprylate (wine-apple-pear): elevated in both vessels; higher in EC-1118
- Fusel alcohol load: reduced (cold fermentation reduces n-propanol and isoamyl alcohol)
- Fermentation time: extended to 28–35 days at 10°C vs. 12–14 days at 18–22°C
- Overall aroma character: shifted from "Belgian spicy-fruity" toward "clean white wine and pear"

**Failure mode:**
Insufficient attenuation at cold temperature (FG above 1.015) due to yeast activity stall; or ester overwhelm — banana-dominant imbalance from WY3068 at high ABV context that reads as defective hefeweizen rather than Belgian-ginjo hybrid.

---

## Step 5: Get Your Recipe

### The question you're answering
**What exactly am I brewing, and what do I do on brew day?**

### Why it matters
The recipe you see in this step is not generated from scratch. It's assembled from the spec's Recipe Parameters table modified by the operator you chose. For `fix`, you get the L8 spec's numbers directly — no changes, just the canonical parameters. For `substitute` or `transpose`, you get the same base recipe with the operator's changes applied and highlighted. This makes the difference visible: you can see exactly what changed and exactly what stayed the same, which is the whole point of confound control.

The scaffold CLI command at the bottom of this step creates the log stub with the frontmatter pre-filled, so you're not typing IDs and dates from scratch.

---

### For `fix` — the base spec parameters, unchanged

Copy these directly into your log's Parameters section:

| Parameter | Target Range | Duvel Reference |
|---|---|---|
| OG | 1.068–1.082 | 1.072 |
| FG | 1.006–1.010 | 1.008 |
| ABV | 8.0–9.5% | 8.5% |
| IBU | 25–35 | 30 |
| SRM | 2–4 | 3 |
| CO₂ volumes | 3.8–4.5 | 4.0 |
| Mash temp | 64–66°C | 65°C |
| Mash duration | 60–90 min | 75 min |
| Pitch temp | 17–19°C | 18°C |
| Peak fermentation | 22–24°C | 24°C |
| Cold conditioning | 3–6 weeks at 0–2°C | 4 weeks |

Yeast: WY3787 Trappist High Gravity (or WY1388 Belgian Strong Ale, or BE-256 Abbaye dry). Malt bill: 88–95% Pilsner malt, 5–12% clear Belgian candi sugar or sucrose. Hops: Styrian Goldings and Saaz, noble character, no dry-hopping.

**Scaffold CLI command:**
```
python tools/new_log.py \
  --operator fix \
  --base-spec "belgian-golden-strong/L8" \
  --title "Belgian Golden Strong House Reference" \
  --layer 1
```

---

### For `substitute` or `transpose` — the base recipe with the change highlighted

**Base recipe** (from `belgian-golden-strong/L8` and `duvel-std-001`):

| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Weyermann Pilsner malt | 4.60 kg (90%) | **No change** | Held constant — not the variable under test |
| Belgian clear candi sugar | 0.51 kg (10%) | **No change** | Held constant |
| Styrian Goldings 60 min | 28 g | **No change** | Held constant |
| Saaz 15 min | 20 g | **No change** | Held constant |
| Saaz flameout | 10 g | **No change** | Held constant |
| OG target | 1.073 | **No change** | Held constant |
| Mash temp | 63°C | **No change** | Held constant |
| Yeast strain | WY3787 Trappist High Gravity | **[→ your substitution here]** | The operator's change |
| Pitch temperature | 18°C | **[→ your temperature here]** | The operator's change (if relevant) |
| Primary fermentation | 18→22°C ramp | **[→ your protocol here]** | The operator's change |

The rows with **No change** are your confound controls. Anything you modify beyond the operator's intended change should be justified in the Confound Controls field — or split into a separate log.

**Scaffold CLI command (for `transpose`):**
```
python tools/new_log.py \
  --operator transpose \
  --base-spec "belgian-golden-strong/L8" \
  --title "Belgian Golden Strong — Ginjo Cold-Fermentation Transposition" \
  --layer 1
```

**Scaffold CLI command (for `substitute`):**
```
python tools/new_log.py \
  --operator substitute \
  --base-spec "belgian-golden-strong/L8" \
  --title "Belgian Golden Strong — [describe your substitution]" \
  --layer 1
```

---

### Worked example — the complete recipe for `duvel-novel-001`

This is the actual log in the system. Everything below came from following this wizard.

**Base spec:** `belgian-golden-strong/L8`
**Operator:** `transpose(technique: ginjo-cold-fermentation, source: sake/L7, target: belgian-golden-strong/L8)`
**Batch ID:** BRW-2026-002
**Log ID:** `duvel-novel-001`

**Grain bill and hops — identical to `duvel-std-001`:**
- 4.60 kg Weyermann Pilsner malt
- 0.51 kg Belgian clear candi sugar (add at 10 min remaining)
- 28 g Styrian Goldings (60 min)
- 20 g Saaz (15 min)
- 10 g Saaz (flameout)

**What the operator changes:**

| Component | Base (`duvel-std-001`) | Experimental (`duvel-novel-001`) |
|---|---|---|
| Yeast — Vessel A | WY3787 Trappist High Gravity | WY3068 Weihenstephan Weizen |
| Yeast — Vessel B | WY3787 Trappist High Gravity | EC-1118 Premier Blanc (wine yeast) |
| Pitch temperature | 18°C | 10°C (both vessels) |
| Primary fermentation | 18→22°C ramp over 7 days | 10°C constant hold |
| Fermentation duration | 12–14 days | 28–35 days |
| Pitch rate | 0.75 MM/mL/°P | 1.25 MM/mL/°P (compensate for cold metabolism) |
| Packaging | Bottle condition | Force carbonate (removes bottle conditioning as a confound) |

**Key process note:** The batch is split post-boil into two 10 L vessels to compare WY3068 (Belgian ester character, cold-tolerant) against EC-1118 (wine yeast, maximum clean ester profile, sake-yeast analog). The wort is identical. Only the organism differs between vessels.

**What you're looking for at assessment:**
- Is phenolic character absent or greatly reduced compared to `duvel-std-001`?
- Are ethyl esters elevated (apple/wine/pear rather than spicy-fruity)?
- Is attenuation sufficient at cold temperature (FG ≤ 1.010 in both vessels)?
- Does either vessel profile feel genuinely novel — different enough from any existing Belgian golden strong to warrant a new spec derivation?

---

## The Brewer's Story

You've had Duvel three times and keep noticing the same thing: somewhere behind the carbonation and the spice, there's a clean fruity note that reminds you more of white wine than beer. Pear. Something almost floral. You can't quite find it when you try to focus on it, but it's there, and it intrigues you more than the phenolic bite that everybody talks about when they talk about Duvel.

You start reading about ginjo sake. You're not a sake person, but a friend brought back a bottle from Japan and you found yourself going back to it three nights in a row. The aroma is extraordinary — melon, pear, something almost jasmine — and it has nothing to do with hops or malt. It comes from fermentation conducted at cold temperatures with stressed yeast. You learn the word *ginjo-ka* and spend twenty minutes reading about acyl-CoA ester synthesis in S. cerevisiae at low temperature. The mechanism clicks: cold fermentation makes more ethyl esters. Suppressed fusel load. Slower, cleaner, more aromatic. The sake brewers don't keep the temperature low for tradition's sake — they do it because the biology produces something different there.

And then you think: that pear note in Duvel. What if you could build it intentionally?

You open the operator workbench and you see `transpose`. Not `substitute` — you'd considered that, swapping WY3787 for something different, but that's just a yeast question. This is bigger than a yeast question. You want to move a technique — the entire cold-fermentation approach — from sake into Belgian golden strong. The selection guide stops you at the right word: *transpose works from living practice; the technique exists somewhere today.* Ginjo fermentation is running in breweries right now. That's your source. Belgian golden strong is your target.

Before you can transpose anything, though, you realize you need an anchor. You don't have a reference batch of Belgian golden strong in the house log. You need to know exactly what the warm-fermented WY3787 version produces before you can claim that your cold-fermented version produces something different. The system is clear about this: run `fix` first. Establish the standard. Then depart from it.

So you brew `duvel-std-001`. You spend a Saturday on it — 75-minute mash at 63°C (beta-amylase territory, maximum fermentability), Styrian Goldings at 60 minutes, Saaz late, candi sugar at the 10-minute mark. WY3787 pitched at 18°C. The fermentation ramps up over a week, peaks at 22°C, and you can smell esters coming off the airlock by day 4. When you cold-crash it a month later and pull the first gravity sample, you already know it's clean. The tasting panel at day 0 gives it threes across the board — expected, for a bottle-conditioned beer at packaging. But the structure is right. Dry. Pale. No diacetyl, no solvent, no off-flavors. You now have a reference.

Three weeks later you brew `duvel-novel-001`. Same grain bill exactly, same hops, same water. The only difference is everything after the boil. You chill the wort 8 degrees lower than last time — down to 10°C — and split it into two vessels. Vessel A gets WY3068 (Weihenstephan hefeweizen, cold-tolerant, high ester); Vessel B gets EC-1118 (champagne yeast, wine-production workhorse, sake-yeast analog). Both go into the fermentation chamber at 10°C. Both stay there for thirty-five days.

The fermentation is slow. You check gravity on day 7 and the numbers are barely moving. You resist the urge to raise the temperature. That's the mechanism: slow, cold, stressed yeast producing esters through the pathway you read about. By day 21 both vessels are grinding down toward terminal gravity. On day 28 you pull aroma samples. Vessel A smells like pear and banana and something fruity you can't quite name. Vessel B is cleaner — white wine, stone fruit, almost sake-adjacent. Neither smells like Belgian golden strong. Neither smells like anything you've brewed before.

You fill in the sensory table for the first time and discover how hard it is to describe aroma without the comparison in front of you. You write "ethyl caproate character — apple/wine" and "isoamyl acetate elevated — pear/banana" and then you pause and realize you're writing down what you predicted six weeks ago in the Hypothesis section, and you don't yet know if you're right. The blind panel will tell you. You send the bottles to four other tasters. The evaluation happens. The numbers come back.

That's the experiment. That's what a first log in the system feels like: one clear question, one honest prediction, a brew day executed against a documented plan, and a tasting that tells you whether you were right. The answer — whatever it is — goes back into the log and becomes the starting point for the next one.

---

## Reference

| Document | When to use it |
|---|---|
| `operators/SELECTION_GUIDE.md` | Step 3 — choosing the right operator |
| `logs/TEMPLATE.md` | Step 4 — filling in every field |
| `NOTATION.md` | Step 4 — canonical operator expression syntax |
| `TASTING_PROTOCOL.md` | Before brew day — plan your panel before you brew |
| `specs/level-5/ale/spec.md` | Step 1 — ale family properties |
| `specs/level-7/belgian-complexity/spec.md` | Step 2 — Belgian tradition context |
| `specs/level-8/belgian-golden-strong/spec.md` | Step 2 — specific style parameters |
| `innovation/logs/duvel-standard/duvel-standard-001.md` | Worked example: the `fix` anchor log |
| `innovation/logs/duvel-novel/duvel-novel-001.md` | Worked example: the `transpose` experiment log |
