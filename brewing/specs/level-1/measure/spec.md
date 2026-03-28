---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Measure — L1 Brewing Primitive

## Primitive
The observation and recording of quantitative brewing parameters — gravity, pH, temperature, volume, dissolved oxygen, IBU, color — at defined points in the brewing process; the feedback operation that converts the brewer's intent into verifiable state.

## Role
Brewing without measuring is programming without logging. You can execute the process perfectly by feel and produce excellent beer occasionally — but you cannot diagnose why a batch failed, cannot reproduce a batch that succeeded, and cannot detect when something is going wrong before it's too late to fix.

Measurement converts qualitative intent into quantitative state. "My mash temperature felt about right" is not reproducible. "My mash temperature was 153°F at 10 minutes and 151°F at 60 minutes" is reproducible and diagnosable. The second brewer can identify drift, can ask why it drifted, can insulate the tun next time, can produce the same beer again.

The key measurement points in a brew day:
- **Pre-mash water temperature** — verifies strike water is correct before grain is added
- **Mash temperature** — verifies and tracks conversion conditions; measured at 10, 30, 60 minutes
- **Mash pH** — verifies mineral and acid adjustments achieved the target
- **Pre-boil gravity** — verifies mash efficiency; predicts whether target OG will be reached
- **Pre-boil volume** — with pre-boil gravity, calculates total fermentables and expected OG
- **OG (original gravity)** — verifies the batch matches the recipe; the starting point for all fermentation calculations
- **Fermentation temperature** — verifies yeast is in optimal range; daily during active fermentation
- **FG (final gravity)** — verifies fermentation is complete and attenuation matched expectations
- **Beer pH** — verifies finished flavor balance; detects infection (abnormally low pH)
- **Package carbonation** — verifies CO2 volumes in finished product

## Properties
- **Instrument calibration** — uncalibrated instruments produce confident wrong measurements; pH meters require two-point calibration with fresh buffer solutions (pH 4.01 and pH 7.00) before each use; hydrometers need temperature correction tables; refractometers need calibration with distilled water to set the zero point
- **Measurement timing** — gravity measured at 60°F and at 140°F are different numbers from the same sample; always correct for temperature using the hydrometer's calibration table or a temperature correction calculator; refractometers read as Brix and require a Brix-to-SG conversion factor (typically 1.04)
- **Refractometer correction after fermentation** — alcohol in fermenting/fermented beer changes the refraction index; Brix readings from a refractometer on beer with alcohol are inaccurate without a correction factor; the Terrill-Gossett formula corrects for this: FG = 1.0000 − 0.0044342 × OGBrix + 0.011688 × FGBrix − 0.0008348 × FGBrix²
- **Forced diacetyl test** — a measurement technique: draw a sample, warm to 60°C for 10–15 minutes, then cool and smell; diacetyl precursors (alpha-acetolactate) are converted to diacetyl by the heat, revealing residual diacetyl potential that the yeast would otherwise handle if given more time; the test confirms readiness to cold-crash
- **Recording** — measurement without recording is ephemeral; a brew log converts measurements into a reproducible recipe and a diagnostic record; digital logging (BeerSmith, Brewer's Friend, Notion, spreadsheet) enables cross-batch trend analysis that handwritten notes cannot
- **Sampling discipline** — samples must be representative of the bulk; draw from below the surface on a stratified vessel; stir or recirculate before sampling; measure in duplicate when a result is unexpected; never sample just once and assume confidence

## Behavior
```
Given: a brewing operation at a defined checkpoint (pre-mash, post-mash, pre-boil, OG, FG, etc.)
Apply: draw representative sample → measure with calibrated instrument
       → correct for temperature if required → record value with timestamp
Yield: quantitative state of the batch at this checkpoint
       → comparison against target reveals variance → variance drives intervention or acceptance
```

## Interactions
- **gravity** — gravity is the L0 atom; measure is the operation that produces a gravity reading
- **ph** — ph is the L0 atom; measure is the operation that produces a pH reading
- **temperature** — temperature is the L0 atom; measure is both a reading operation and a correction factor for other measurements
- **all process operations** — every L1 operation (mash, boil, ferment, condition) has measurement checkpoints; measure is the cross-cutting observation operation
- **acidify** — acidify depends on measure to know whether the pH target has been reached; the two operations form a feedback loop

## Failure Modes
- **Uncalibrated pH meter** — produces readings up to 1 full pH unit off; leads to over- or under-acidification; most common measurement error in homebrewing
- **No temperature correction on hydrometer** — a sample at 90°F reads lower gravity than the same wort at 60°F; uncorrected readings underestimate OG by 2–4 points
- **Measuring without recording** — the measurement was taken; nothing was learned; the next batch cannot benefit from it
- **Trusting a single FG reading** — one reading doesn't confirm fermentation is complete; two readings 48 hours apart at the same value does
- **Confirmation bias** — measuring, getting an unexpected result, and assuming the instrument is wrong rather than the batch; re-measure with a different instrument before dismissing

## Composes Into
- **brew-log** — the accumulated record of measurements across a batch and across batches; the primary tool for process improvement
- **efficiency** — mash efficiency is calculated from pre-boil gravity + volume measurements
- **recipe-calibration** — comparing measured OG/FG against recipe targets reveals systematic errors in the process that can be corrected

## uncode.it Analog
**tap** — Measure is `tap`: it observes the current value of a stream without consuming it or changing it, then passes the value along unchanged. Like `tap(log)(value)` which records the value for inspection without modifying the pipeline, `measure` draws a sample, records what it observes, and returns the process to its normal state. The batch continues; the measurement is recorded. The process is not interrupted by being observed — it is only better understood.
