---
type: operator
symbol: optimize
arity: 3
layer: 4
---

# optimize — Brewing Algebra Operator

## Signature
```
optimize(target: quality_metric, parameters: [spec_component], method: statistical_approach) → optimal_parameter_set
```

## What It Does

Applies a systematic, often statistical method to find the parameter settings that produce the best outcome on a defined target metric. The optimization process explores the parameter space efficiently — more efficiently than intuition or one-factor-at-a-time experimentation — and produces a recipe that may not have been reached by any individual brewer's judgment.

`optimize` is distinct from `fix` (which studies one variable while holding others constant) and from `sense` (which measures process state). `optimize` actively searches for the best combination of parameter values across multiple variables simultaneously, using the results of each experimental batch to inform the next.

**Key question before applying:** Is the target metric well-defined and measurable? Optimization requires a clear objective function: the thing being maximized or minimized must be quantifiable. "Best-tasting beer" is not an optimization target. "Highest trained panel score on the hop aroma dimension (1–10)" is an optimization target.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `target` | The quality metric being optimized (must be measurable) |
| `parameters` | The recipe or process variables being adjusted |
| `method` | The statistical or algorithmic approach |
| `constraints` | Bounds on each parameter (the legal range to explore) |

---

## Optimization Methods

### One-factor-at-a-time (OFAT) — baseline
Change one variable per batch; hold all others fixed. This is the `fix` operator applied sequentially. Efficient for one variable but misses interaction effects between variables.

Limitation: if hop rate and dry-hop temperature interact (they do — biotransformation is temperature-dependent), OFAT on each variable separately will not find the optimum of the combination.

### Full factorial design
Test all combinations of all parameter levels. If 3 parameters × 3 levels each: 3³ = 27 batches. Complete; misses nothing; expensive at scale.

Practical for small parameter sets (2–3 variables, 2–3 levels each). Impractical for large parameter sets.

### Fractional factorial design
A carefully selected subset of the full factorial. If 5 parameters × 2 levels: 2⁵ = 32 batches (full factorial) → 2^(5-2) = 8 batches (fractional factorial with resolution III or IV). Misses some higher-order interaction effects; captures main effects and two-way interactions efficiently.

Standard in process engineering. Requires statistical software to design and analyze (JMP, R, Python with scipy).

### Response surface methodology (RSM)
Maps the relationship between parameters and the target metric as a continuous surface. Identifies not just which factor levels produce good results, but the shape of the response — where the optimum is, how sharp the peak is, and what the gradient is in each direction.

- Central composite design (CCD): tests points at center, edges, and corners of the parameter space
- Box-Behnken design: more efficient than CCD for certain parameter counts
- Output: a quadratic model of the response surface that can be analytically optimized

Used in: pharmaceutical formulation, food science, materials engineering. Increasingly in brewing research (optimization of dry-hop contact time, temperature, and rate for thiol expression; optimization of mash temperature for target attenuation).

### Bayesian optimization
Uses a probabilistic model (Gaussian process or similar) to predict which parameter combination is most likely to improve the target metric, given results so far. Explores efficiently even when each experiment is expensive. Learns from each batch result; recommends the next batch to run.

Efficient for continuous parameter spaces. Requires modeling software or Python library (scikit-learn, GPyOpt). Higher setup complexity than RSM; better performance for expensive experiments (commercial batch size, large parameter space).

### Sensory-guided optimization (human-in-the-loop)
A trained sensory panel rates each experimental batch on defined dimensions. Panel scores are the target metric. The optimization algorithm recommends the next parameter set based on panel feedback. Human sensory perception is the objective function.

This is the most practically relevant method for brewing: the target is always ultimately human perception, not an instrument reading. The instrument readings (`sense`) are proxies for perception; sensory-guided optimization uses the actual signal.

---

## Documented Optimizations

### Dry-hop parameter optimization (NEIPA)
Target: maximum 3-MH/3-MHA thiol expression (measured by GC-MS at ppb level)
Parameters: dry-hop rate (g/L), dry-hop temperature (°C), contact time (hours), addition timing (during vs. after fermentation)
Method: RSM with central composite design
Result: optimal combination identified that produces 3× higher thiol expression than baseline; parameter recommendations specific to this wort and yeast combination

### Mash temperature optimization for target FG
Target: terminal gravity within ±0.002 SG of target across 20 batches
Parameters: mash temperature, mash thickness (L/kg), mash duration
Method: fractional factorial (3 parameters × 3 levels = 9 batches instead of 27)
Result: identified that mash thickness interacts with temperature — the temperature set point that produces target FG at 2.5 L/kg is 0.5°C different from at 3.0 L/kg

### Kettle sour pH optimization
Target: terminal pH of 3.55 ±0.05 in 16 hours
Parameters: lacto pitch rate (cells/mL), pre-acidification pH, temperature (°C), blanket gas (CO₂ vs. nitrogen)
Method: OFAT series across 8 test batches
Result: temperature and pre-acidification pH are the dominant factors; pitch rate above a threshold has no additional effect

---

## Limits

**Optimization requires measurement:** If the target metric cannot be measured precisely, optimization cannot proceed. "Best-tasting" requires a calibrated sensory panel. "Most hoppy" requires either a thiol assay or a defined sensory protocol. The measurement infrastructure must exist before optimization is possible.

**Optimization is local:** An optimization that finds the best combination of parameters in the explored space has found a local optimum. If the global optimum is outside the explored range, it will not be found. Setting parameter bounds wisely (based on brewing knowledge, not just convenience) is important.

**Recipe optima are not stable:** An optimum found with one hop crop, one maltster's output, and one yeast generation may shift when any of these inputs changes. Optimization results are calibrated to specific inputs. They must be re-evaluated when inputs change significantly.

---

## Composes With

- `sense` — optimization requires precise measurement; `sense` provides the measurement infrastructure that makes target metrics quantifiable
- `model` — the optimization uses a model of the response surface; `model` builds that model from experimental data; they are tightly coupled
- `fix` — `fix` is OFAT optimization; it is a special case of `optimize` with one variable. OFAT is the starting point before multi-variable methods are warranted
- `document` — every optimization experiment must be documented; the derivation log is the experimental record that the optimization algorithm reads and writes
