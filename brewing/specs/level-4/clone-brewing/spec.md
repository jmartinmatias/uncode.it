---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: retry
---

# Clone-Brewing — L4 Brewing Pattern

## Primitive
The structured practice of reverse-engineering a target commercial or craft beer through sensory analysis, recipe hypothesis, iterative brewing, and blind comparative tasting — converging on a recipe that reproduces the target beer's character within acceptable tolerance.

## Role
Clone-brewing is the applied science of working backwards. Every other recipe pattern starts from ingredients (grain-bill, hop-schedule) and projects forward to a finished beer. Clone-brewing starts from a finished beer and works backward to its ingredients. The target is defined by taste, not by a recipe document.

The pattern is useful beyond its most obvious application (reproducing a favorite commercial beer). It trains the brewer's ability to identify specific ingredients and techniques by taste — a skill that transfers directly to original recipe design. A brewer who cannot identify that a beer is brewed with Cascade and Centennial hops cannot reliably design a recipe that produces the character they want. Clone-brewing builds that sensory-to-ingredient mapping.

The pattern has five stages:

**Stage 1 — Target analysis**: purchase multiple bottles of the target beer; taste fresh and again after 1 week; identify style, color (SRM estimate), bitterness (IBU estimate), gravity (ABV on label → OG estimate), aroma (hop variety identification), flavor (malt character, yeast esters), mouthfeel (body, carbonation).

**Stage 2 — Recipe hypothesis**: from the sensory analysis, construct a recipe hypothesis. Use style guidelines as a prior; adjust toward observed characteristics. For commercial beers, public information (label claims, brewer interviews, ingredient lists where available) informs the hypothesis.

**Stage 3 — First clone attempt**: brew the hypothesized recipe; ferment and condition normally.

**Stage 4 — Blind comparative tasting**: taste the clone alongside the target in identical glassware, blind (neither glass labeled). Note specific differences: "mine is darker," "mine is more bitter," "theirs has more tropical fruit," "mine finishes drier."

**Stage 5 — Recipe adjustment and rebrew**: adjust one or two variables based on comparative tasting findings; brew again; repeat Stage 4. Iterate until blind tasting produces no consistent preference or identified difference.

## Properties
- **Blind tasting discipline** — serving both beers blind is not optional; confirmation bias is automatic and powerful; the brewer who knows which glass is theirs rates theirs better even when the beers are identical; use numbered cups, randomized by a third party; triangle test protocol (identify which of three samples is different, with two being identical) is more sensitive than simple side-by-side comparison
- **Iteration count** — most clones require 2–4 iterations to achieve close approximation; rare clones converge in 1; some remain elusive indefinitely (proprietary yeast strains unavailable commercially; terroir-specific character from house wild yeast; water profiles from unique geological sources); knowing when to declare "close enough" is itself a skill
- **Variable isolation** — change one or two variables per iteration; changing five variables simultaneously prevents identifying which change produced the improvement; the discipline of changing one variable is the experimental method applied to recipe development
- **Information sources** — public brewer interviews (Good Beer Hunting, Craft Beer & Brewing, podcast transcripts); brewery website ingredient disclosures; GABF and World Beer Cup competition category scores (style placement provides style constraints); Beer Advocate and RateBeer detailed reviews (crowd-sourced sensory data); beer bloggers who document technical details; BJCP judge notes from competition entries
- **Water profile reconstruction** — water is the most commonly overlooked clone variable; many brewing cities have published water profiles: Burton-on-Trent (high sulfate, calcium); Pilsen (nearly pure, very soft); Dublin (moderate bicarbonate); Munich (moderate carbonate); using the target brewery's source water profile often closes the gap that correct grain and hops cannot
- **Staleness management** — the target commercial beer continues aging after purchase; a clone brewed today compared to a commercial bottle from last month is comparing different states; purchase commercial beer as fresh as possible (check production dates); compare both beers at similar ages from their respective package dates
- **Proprietary yeast ceiling** — some clones cannot fully converge because the target uses a proprietary house yeast; find the closest commercially available strain by researching the brewery's regional tradition; Belgian Saison with W-3724 might approximate a house strain but can never reproduce it exactly; this is a known limitation of the pattern

## Behavior
```
Given: target commercial beer (multiple bottles, fresh)
Apply: Stage 1: sensory analysis → estimate OG, IBU, SRM, yeast character, hop varieties
       Stage 2: construct recipe hypothesis
       Stage 3: brew hypothesis
       Stage 4: blind comparative tasting → identify specific differences
       Stage 5: adjust 1-2 variables → rebrew → repeat Stage 4
       → iterate until blind comparison produces no consistent difference
Yield: a recipe that produces a beer indistinguishable from the target
       in blind comparative tasting + trained sensory-to-ingredient mapping
```

## Interactions
- **off-flavor-diagnosis** — off-flavor-diagnosis identifies what went wrong in a batch; clone-brewing identifies what's different between two correct beers; both require trained sensory evaluation but ask different questions
- **water-adjustment** — water profile is one of the most commonly overlooked clone variables; a Burton-on-Trent IPA brewed with Pilsen-soft water tastes different even with identical grain and hops
- **brew-log** — each clone iteration is logged in full; the brew-log is the iteration record; without it, the brewer cannot know what was changed between iterations
- **yeast-profile** — proprietary yeast strains are the most common ceiling in clone-brewing; when the target's yeast is unavailable, find the closest available strain; some clones cannot fully converge because of yeast

## Failure Modes
- **Not tasting blind** — the brewer always prefers whichever beer they know is theirs; false convergence; the clone appears to match before it does
- **Changing too many variables per iteration** — 3-iteration clone that changes 4 variables each time; 64 possible combinations; impossible to identify which change produced improvement
- **Ignoring water chemistry** — matching grain and hops but not water; significant differences remain unexplained; water adjustment is a required variable in any serious clone attempt
- **Targeting a beer in poor condition** — cloning a beer from a bottle that was heat-damaged or old; the target is not representative of the intended beer; the clone converges on a damaged product
- **Declaring success without blind comparison** — the brewer side-by-sides both beers knowing which is which and decides they match; this is not evidence

## Composes Into
- **recipe-development** — clone-brewing trains the sensory skills that make original recipe development more reliable; the same ingredient-to-taste mapping applies in reverse
- **collaboration-brewing** — understanding another brewery's recipe well enough to collaborate on a joint batch; clone-brewing is the due diligence
- **style-mastery** — brewing 5 clones of great examples within a style produces deeper style understanding than reading any number of style guides

## uncode.it Analog
**retry** — Clone-brewing is `retry`: it attempts a recipe, evaluates the result against a target, and if the result doesn't match, retries with adjusted parameters — iterating until the match condition is met or the retry limit (brewer's patience) is reached. Like `retry(brew, until(blindMatchesTarget), maxAttempts(5))`, the pattern encodes the expectation that the first attempt will not succeed and that iteration with feedback is the mechanism of convergence, not single-shot perfection.
