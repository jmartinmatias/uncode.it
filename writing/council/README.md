# unwrite.it Council

The copywriting council evaluates primitives on 5 dimensions reflecting what matters in writing that converts.

## Dimensions

| Dimension | Question | Gate |
|-----------|----------|------|
| **Accuracy** | Is every claim true, verifiable, and defensible? | Hard gate |
| **Conversion** | Does this drive the desired action? | Core function |
| **Clarity** | Is the message impossible to misunderstand? | Reader experience |
| **Flow** | Does it maintain momentum in the copy sequence? | Structural fit |
| **Ethics** | Does it respect the reader? | Hard gate |

## Scoring

- **Pass threshold:** average ≥4.0, no individual dimension below 3.0
- **Hard gates:** Accuracy and Ethics — copy that lies or manipulates fails regardless of conversion rate or craft quality
- **Scores:** 1.0–5.0 per dimension, one decimal place

## Usage

Each agent file is a standalone judge prompt. Run the relevant agent against a copy primitive to get a scored verdict. Run all five to get a full council evaluation.

## Files

- `accuracy.md` — Factual truth and defensibility
- `conversion.md` — Action-driving effectiveness
- `clarity.md` — Readability and unambiguous communication
- `flow.md` — Sequential momentum and coherence
- `ethics.md` — Reader respect and regulatory compliance
