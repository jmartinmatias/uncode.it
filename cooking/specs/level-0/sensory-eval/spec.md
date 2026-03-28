---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: tap
---

# Sensory-Eval — L0 Cooking Primitive

## Primitive
Evaluation of taste, smell, texture, sight, and sound; the feedback loop that corrects all cooking and serves as the ultimate arbiter of culinary quality.

## Role
Sensory evaluation is the correction mechanism of cooking. Every other primitive operates in the world; sensory-eval reports back what the world produced. Without it, cooking is open-loop: you apply processes and hope for the correct result. With it, cooking is closed-loop: you apply processes, evaluate, and correct continuously. Sensory-eval is why cooking can be learned through practice.

## Properties
- **Multi-channel** — sight (color, doneness, texture), smell (aroma development), taste (flavor balance), touch (texture, doneness), sound (sizzle, crust integrity)
- **Real-time feedback** — evaluation occurs during and after each stage, enabling continuous correction
- **Calibration-dependent** — accuracy depends on reference experience; an uncalibrated palate gives noisy signals
- **Progressive** — evaluation at each stage enables corrections before they become irreversible
- **Subjective but trainable** — individual variation exists, but expertise converges toward shared standards

## Behavior
```
Given: an ingredient or dish at any stage of preparation
Apply: multi-sensory evaluation against a target state
Yield: a signal indicating (a) current state, (b) deviation from target,
       (c) what correction is needed, if any
```

## Interactions
- **taste** — the L1 operation that executes sensory evaluation at the flavor level
- **season** — correction signal from sensory-eval triggers seasoning adjustment
- **change** — sensory-eval detects when change has occurred and whether it crossed the target threshold
- **loss** — sensory-eval identifies irreversible failures early when something can still be done
- **all techniques** — every technique uses visual and tactile cues as completion signals

## Failure Modes
- **Palate fatigue** — repeated tasting desensitizes detection; later evaluations are less accurate
- **Missing reference experience** — cannot evaluate what you've never tasted; training data gap
- **Single-sense evaluation** — only tasting, ignoring sight/smell/sound; misses important signals
- **Evaluating too hot/cold** — fat perception and flavor balance change with temperature; hot dish evaluated cold gives wrong signal
- **Confirmation bias** — expecting a good result and perceiving one regardless of reality

## Composes Into
- **taste** — the L1 operation implementing sensory-eval at the flavor stage
- **season** — sensory-eval → correction signal → season to adjust
- **all techniques** — sensory cues serve as doneness markers (spring test for cake, clear juices for roast)
- **epistemological foundation** — sensory-eval is the court of last resort for all cooking knowledge

## uncode.it Analog
**tap + compare** — Sensory-eval is tap (observe without altering) combined with compare (evaluate against a reference): it lets you inspect the current state of a dish in-pipeline without changing it, and then measure that state against the target, generating a correction signal. Without it, you are cooking blind.
