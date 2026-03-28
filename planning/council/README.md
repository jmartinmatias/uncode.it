# Planning Council

The planning council evaluates primitives on 5 dimensions reflecting what matters in turning intent into execution.

## Dimensions

| Agent | File | Focus |
|---|---|---|
| Executability | `executability.md` | Real-world feasibility given actual people, time, and constraints |
| Dependency Soundness | `dependency-soundness.md` | Correct identification and sequencing of all dependencies |
| Clarity | `clarity.md` | Actionable specificity — single owners, defined done, explicit assumptions |
| Resilience | `resilience.md` | Graceful degradation when the plan meets reality |
| Throughput | `throughput.md` | Rate of valuable output, bottleneck elimination, and parallelization |

## Pass Threshold

A primitive passes the planning council when:
- Average score across all 5 dimensions is **≥ 4.0**
- No individual dimension scores **below 3.0**

## Hard Gate

**Executability is a hard gate.** A plan that cannot actually be executed fails the council regardless of how clearly it is written, how well its dependencies are mapped, or how resilient it appears on paper. A beautiful unexecutable plan is not a plan — it is a document.

## Usage

Run each dimension agent against the primitive independently. Collect the 5 scores. Compute the average. Apply the hard gate check. Issue the council verdict.
