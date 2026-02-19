# WORKFLOW SPEC: W0.7 Cross-Language Propagation

## Purpose
How to produce implementations in Language B after Language A is locked.

## Forks

### Fork A: Independent Build (baseline)
- Each language built from scratch, same spec
- No cross-reference between languages
- Clean but redundant work

### Fork B: Reference Implementation
- First language (TypeScript) becomes the "reference"
- Subsequent builders receive: spec + reference implementation
- "Here's how this was solved in TypeScript. Now do it idiomatically in Python."
- Hypothesis: reference reduces ambiguity, fewer retries
- Risk: non-idiomatic output (Python that looks like TypeScript)

### Fork C: Transpilation
- Agent translates locked TS implementation to target language
- Council evaluates idiom-compliance heavily
- Hypothesis: faster than building from scratch
- Risk: loses language-specific optimizations

### Fork D: Parallel + Cross-Check
- All 4 languages built independently from spec (like Fork A)
- Then: cross-check agent compares all 4 implementations
- "Do all 4 languages produce the same behavior for the same inputs?"
- Hypothesis: catches spec ambiguities that single-language builds miss
- Bonus: discovers language-specific edge cases (JS falsy vs Python falsy)

## The Compound Multiplier
This workflow determines how fast we can scale from 1 language to 4.
- Fork A: 4x build cost
- Fork B: ~2.5x (reference speeds up subsequent builds)
- Fork C: ~1.5x (transpilation is cheap but needs idiom review)
- Fork D: 4x + verification cost, but highest correctness

Measure: total cost × total quality for all 4 implementations.
