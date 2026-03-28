---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: stream
---

# Brew-Log — L2 Brewing Structure

## Primitive
The accumulated, time-ordered record of measurements, observations, and decisions made during a brewing batch — from recipe design through finished package — that transforms ephemeral brewing activity into reproducible process knowledge.

## Role
`measure` (L1) produces individual observations. `brew-log` is the structure those observations accumulate into. Without brew-log, measurement evaporates. A brewer who measured OG at 1.054 and recorded nothing has learned nothing that carries forward. A brewer who logged OG 1.054, mash pH 5.3, pitch rate 0.75M cells/mL/°P, fermentation temperature 67°F, FG 1.010, total conditioning 14 days has a reproducible recipe and a diagnostic record.

The brew-log serves three distinct functions:

1. **Reproduction**: the log contains the actual parameters used, not the intended parameters. The recipe said mash at 153°F; the log records that the mash ran at 151°F for 75 minutes. The recipe is the plan; the log is the truth. When a batch needs to be reproduced, the log — not the recipe — is the authoritative source.

2. **Diagnosis**: when a batch fails, the log contains the evidence. Off-flavor in the finished beer? The log shows fermentation temperature spiked to 75°F on day 2. Efficiency lower than expected? The log shows pre-boil gravity was 1.042 against a target of 1.048. Without the log, diagnosis is speculation.

3. **Evolution**: comparing logs across batches reveals systematic patterns. Efficiency consistently runs 72% instead of the assumed 75%? All future recipes should be built on 72%. A particular yeast strain consistently needs 72-hour diacetyl rest to clear? The log confirms this. The brew-log converts individual batch experience into calibrated system knowledge.

## Properties
- **Batch identifier** — unique identifier linking the log to the recipe, yeast generation, and package
- **Recipe reference** — pointer to the recipe that was intended; enables comparison of planned vs. actual
- **Measurement records** — time-stamped entries for each `measure` operation: gravity, pH, temperature, volume
- **Decision log** — notes on deviations, interventions, and their reasons ("added 1 mL lactic acid at mash-in to reach 5.3 pH")
- **Sensory notes** — tasting observations at key points: post-fermentation, post-conditioning, finished package
- **Outcome assessment** — final verdict: did the batch meet the style target? what to change?

## Behavior
```
Given: a brewing session in progress (or completed)
Apply: record each measurement with timestamp → log deviations from recipe
       → record sensory observations → record final assessment
Yield: a complete time-ordered record of the batch:
       - actual parameters for reproduction
       - variance from recipe for diagnosis
       - patterns across batches when compared to previous logs
```

## Interactions
- **measure** — every `measure` operation writes an entry to the brew-log; the log is measure's persistent store
- **recipe** — brew-log references the recipe and records actual vs. intended values for every parameter
- **fermentation-profile** — actual fermentation temperatures and transitions are logged against the planned profile
- **efficiency** — efficiency is calculated from brew-log measurements (pre-boil gravity + volume + grain-bill)
- **yeast-profile** — actual attenuation achieved is recorded against yeast-profile's predicted attenuation range

## Failure Modes
- **Not logging during the session** — retrospective logging from memory is inaccurate; key numbers are forgotten or rounded; the log loses diagnostic value
- **Logging recipe instead of actuals** — recording what you intended rather than what you measured; the log confirms the plan, not the reality
- **No sensory notes** — gravity and pH without flavor observations produce an incomplete record; the log cannot distinguish technically correct beer from poor-tasting beer
- **No outcome assessment** — logging without reflection; the patterns that improve future batches are never extracted
- **Disconnected logs** — batch logs not linked to recipes, yeast generations, or water profiles; the data exists but cannot be queried against the variables that produced it

## Composes Into
- **recipe-calibration** — comparing brew-logs across batches reveals systematic offsets (efficiency, attenuation, hop utilization) that should be built into recipe design
- **yeast-bank** — log entries for each yeast generation track generation count, pitch rate, fermentation performance, and when a culture should be retired
- **process-consistency** — the pattern across brew-logs is the definition of process consistency; variance in the logs is variance in the process

## uncode.it Analog
**stream** — Brew-log is `stream`: it is a time-ordered sequence of values (measurements, observations, decisions) that accumulates over the lifetime of a batch. Like a stream, entries arrive in order, are appended not modified, and the full sequence is required to reconstruct the state at any point. The brew-log doesn't summarize the batch — it is the batch, recorded as it happened.
