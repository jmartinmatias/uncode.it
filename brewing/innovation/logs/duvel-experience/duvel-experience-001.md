---
id: duvel-exp-001
date: 2026-03-29
brewer: house
layer: 2
operator: unfold
base_spec: belgian-strong-ale
prior_log: duvel-novel-001
status: hypothesis
---

# The Three States of Duvel — A Temperature-Trajectory Tasting Experience

## Observation

The Duvel-style Belgian golden strong (`duvel-std-001`) and its ginjo cold-fermentation variant
(`duvel-novel-001`) both spend weeks at near-freezing temperatures before packaging. Most drinkers
encounter the beer as a single fixed state: fridge-cold, poured once, consumed. But this beer is not
a fixed object. Its carbonation, aroma volatility, ester perception, and apparent bitterness all change
dramatically across the 6–16°C serving temperature window. The encounter with this beer at 4°C is a
fundamentally different sensory experience than the same beer at 14°C — different enough to constitute
two distinct products from the same liquid. This log designs a product encounter using `unfold` to
present the beer as a deliberate temperature trajectory rather than a single static moment.

## Hypothesis

**Mechanism:** `unfold(duvel-novel-001, temperature_trajectory: 4°C → 8°C → 14°C)`

`unfold` designs a beer as a sequence of distinct states across time. In this application, the axis of
change is temperature rather than calendar months: the same pour, allowed to warm through three defined
temperature stages, produces three meaningfully different drinking experiences. The product is the
trajectory, not any single temperature.

At 4°C: CO₂ is maximally dissolved; aroma suppressed; bitterness muted; the beer presents as cold,
bright, effervescent, almost sparkling-wine-like. The cold-fermented ester character from the ginjo
variant is nearly invisible at this temperature — only the carbonation and crispness register.

At 8°C: first aromas release — ethyl caproate (apple/wine) and isoamyl acetate (pear) begin to volatilize;
bitterness from the Saaz additions becomes perceptible; the beer reveals its Belgian identity.

At 14°C: the full ester profile is expressed; alcohol warming becomes apparent; the candi sugar dryness
is perceived against the ester sweetness; mouthfeel softens as CO₂ partially degasses; this is the beer
at maximum complexity.

The designed encounter serves all three states intentionally, with a guided sensory cue at each stage.

**Expected encounter outcome:** Drinkers who experience only the 4°C state describe a crisp, refreshing
strong ale. Drinkers who experience the full trajectory understand that the beer is telling a story
across time — it opens up, reveals itself, becomes something different. The memory of the trajectory
is more durable than any single temperature. This is the Instagram-worthy moment: the glass has visibly
changed — fog has cleared, head character has shifted from dense white to creamier retention, color
appears to deepen perceptibly (temperature and visual psychology interact).

**Failure mode:** The trajectory is too slow or too fast to be practically controlled in a tasting
setting; or the ester character of the ginjo variant is too subtle to be noticed across the temperature
stages (the unfold collapses to a single-state encounter because the states are indistinguishable).

---

## Experience Design

### Format name
**"The Three States" — A Temperature Tasting of the Ginjo Belgian Strong**

### Setting and context

Not a standard bar or taproom experience. Designed for a single-table tasting of 4–8 guests, or a
format-led product launch evening (12–24 guests, staggered at small tables).

**Physical setting requirements:**
- Low lighting, no background music competing with conversation
- Each guest seated; small wooden table; no standing service
- A single white card at each place: the "temperature map" — a small printed diagram of the
  three states with serving temperature and expected sensory note (minimal, not a paragraph — one
  phrase per stage: "cold / bright / just the carbonation", "opening / first aromas", "open / full")
- A single tulip glass per guest (not replaced between stages — the same glass tracks the journey)
- No phone prompt needed: the temperature card IS the story delivery mechanism

**What is not served:** No food at the tasting itself. The experience is designed as a solo-ingredient
encounter — the beer is the only thing. Food pairings are offered as a separate second act after the
trajectory is complete.

### Serving protocol

**Preparation (before guests are seated):**
- Bottles stored at 0°C minimum 24 h before the event; pour at 4°C
- Pour each glass: 180 mL (not a full serving — enough to spend 15–20 min across all three stages)
- Serve immediately; glass should show visible condensation

**Stage 1 — Cold (4°C, pour immediately):**
- Host instruction: "Start here. Say nothing yet. Drink."
- Expected sensory: carbonation is assertive, almost champagne-like; the beer is pale gold, vigorous
  white head; aroma is minimal — faint wheat note; mouthfeel is sharp and cleansing
- No tasting note card needed at this stage — the cold speaks for itself

**Stage 2 — Opening (8°C, approximately 8 minutes after pour):**
- Host instruction: "Notice what changed." One sentence only.
- Expected sensory: aroma visibly released — pear and apple ester now perceptible above the glass;
  carbonation slightly softer; bitterness (Saaz, 30 IBU) now perceivable against the background
- The temperature card shows: this is stage 2

**Stage 3 — Open (14°C, approximately 18 minutes after pour):**
- Host instruction: "This is the same beer. Is it?"
- Expected sensory: full ester profile (ethyl caproate prominent; isoamyl acetate supporting); alcohol
  warmth perceptible; bitterness integrated with malt; the CO₂ at 4.0 vol has partially evolved —
  mouthfeel is rounder; head has settled to a fine white ring; the beer appears visually deeper, richer
- Drinkers now have a question: when was this beer "correct"?

### Post-trajectory pairing (optional second act)

After the trajectory is complete and the glass is finished, a single small pairing plate is served:

| Pairing element | Interaction |
|---|---|
| Aged Gouda (18-month minimum) | Crystalline tyrosine texture against the dry carbonated finish; butterscotch of the cheese mirrors the candi sugar dryness; the ester matches |
| Candied ginger sliver | Amplifies the spice-ester note; brings attention to what WY3068 suppressed (no 4VG) vs. what the ginger adds back |
| Single buckwheat honey spoon | Directly narrates the sugar component: "the candi sugar in the beer came from this starting point; this is what we drove off in the ferment" |

The pairing is served simultaneously; no sequence specified. The guest constructs their own combinations.

### Photography / shareability

The designed Instagram moment is not the food — it is the glass at Stage 2 (8°C), when the glass
fog has just cleared, the beer shows brilliant pale gold with a luminous quality, and the ester aroma
is present but the glass is not yet sweating. The temperature card in frame (black card, white type,
minimal) positions the experience as intentional, not accidental.

**One thing the host says that guests will repeat:** "The beer is colder than you think it should be,
and warmer than you think it's allowed to be. The interesting part is in between."

### Availability and limiting design

`unfold` composes naturally with `limit`. This experience is designed as a quarterly closed-format
event: 12 guests maximum, invitation or lottery, around the release of each new batch of the ginjo
variant. Each event corresponds to a specific batch number. The scarcity is batch-specific — not
just "limited release" but "batch 3, event 2 of 2." The batch identity becomes part of the narrative.

---

## Parameters

### What the brewer controls
| Variable | Design choice |
|---|---|
| Pour temperature | 4°C (non-negotiable; requires temperature monitoring at pour) |
| Glass type | Tulip or goblet; 250–300 mL capacity; no nonic pint |
| Pour volume | 180 mL (enables full trajectory before finishing) |
| Time to Stage 2 | ~8 min (ambient temperature dependent; give guidance on card) |
| Time to Stage 3 | ~18 min (ambient temperature dependent) |
| Room temperature | 18–20°C (important — too cold a room slows the unfold) |
| Communication | Temperature card (one per guest); host narration (three scripted one-liners) |

### What varies per event
| Variable | Notes |
|---|---|
| Batch character | Each batch of ginjo variant will have slightly different ester intensity; calibrate host narration |
| Group composition | Technical vs. non-technical guests; host adjusts density of sensory language |
| Second act pairings | Seasonal variation of pairing plate acceptable; core elements (Gouda, ginger) stable |

---

## Operator Notes

*Key design decisions:*

The choice of `unfold` over `stage` is deliberate. `stage` would design different vessels or carbonation
formats for the same beer. `unfold` designs the beer as a sequence of states — in this application, the
states are defined by temperature progression within a single pour. The beer unfolds in the glass in
real time. The product is the experience of that unfolding, not the beer at any fixed state.

The choice to use no food during the temperature trajectory is also deliberate. Food would create
sensory interference that competes with the temperature-driven changes in the beer itself. The trajectory
must be clean. The pairing serves as contrast: it clarifies what the beer is by showing what it is not.

The temperature card (not digital, not QR, printed on physical card) is a critical design element.
It names the stages without describing them — it tells the guest that there are stages without predicting
what they will experience. This preserves the discovery while scaffolding attention. A QR code fails
this function because engagement with a phone removes attention from the glass at precisely the moment
the beer is changing.

---

## Result / Evaluation

### Did the trajectory produce three perceivably distinct states?
| Stage | Distinct from prior stage? | Key sensory delta |
|---|---|---|
| Stage 1 → Stage 2 | (to evaluate) | Expected: aroma onset |
| Stage 2 → Stage 3 | (to evaluate) | Expected: ester full expression, CO₂ softening |

### Drinker experience report
*Collect at event; key question: "At which temperature was this beer best? Was there a right answer?"*

### Outcome label
- [ ] Dead end — stages indistinguishable; experience collapses; trajectory concept doesn't hold
- [ ] Variant — slight perception shift; interesting but not worth the design overhead
- [ ] Significant — three clearly distinct states; trajectory narrative resonates; guests articulate the experience
- [ ] Candidate — the format itself is a new product type; a temperature-trajectory tasting as a repeatable event format with commercial and editorial value

---

## Next

If the trajectory is distinct and the event format resonates:
- Document as a repeatable format spec: "temperature-trajectory tasting / L2 encounter protocol"
- Apply the same format to the standard `duvel-std-001` vs. `duvel-novel-001` as a side-by-side:
  same trajectory, two glasses — the delta between warm and cold fermentation becomes audible across
  the temperature arc
- Compose with `narrate`: the ginjo transposition story becomes the verbal frame for the event;
  the question "what does a Belgian beer become if it's brewed like sake?" is the one-sentence hook
- Apply `limit`: define batch-specific events with numbered invitations; this becomes the house
  flagship experience format tied to the ginjo variant release calendar
