# SCENARIOS: council
# HOLDOUT

## S1: Evaluate well-formed code -- all lenses pass
- const c = council(); const r = await c.evaluate("export function identity<T>(x: T): T { return x } // identity primitive", "Implement identity function that returns its input", "typescript"); r.pass === true; r.aggregate >= 0.7; r.scores.length === 5

## S2: Evaluate empty code -- all lenses fail
- const r = await c.evaluate("", "Implement a complex router", "typescript"); r.pass === false; r.aggregate < 0.7

## S3: Per-lens scores are accessible
- const r = await c.evaluate(code, spec, "typescript"); const correctness = r.scores.find(s => s.lens === "correctness"); correctness !== undefined; typeof correctness.score === "number"; typeof correctness.feedback === "string"; typeof correctness.pass === "boolean"

## S4: Weighted aggregate calculation
- council with members: [{ lens: "correctness", weight: 3 }, { lens: "style", weight: 1 }]. If correctness scores 0.9 and style scores 0.5, aggregate = (0.9*3 + 0.5*1) / 4 = 0.8

## S5: Custom lensThreshold
- council({ lensThreshold: 0.9 }); code that scores 0.7 on correctness. r.scores.find(s => s.lens === "correctness").pass === false (despite decent score)

## S6: Custom aggregateThreshold
- council({ aggregateThreshold: 0.95 }); code scoring 0.9 overall. r.pass === false

## S7: synthesize() feedback for failing lenses
- scores with correctness.pass = false, style.pass = true. c.synthesize(scores) includes "[correctness]" but not "[style]"

## S8: synthesize() when all pass
- All scores have pass: true. c.synthesize(scores) === "All evaluation criteria met."

## S9: Custom evaluator function
- council({ members: [{ lens: "correctness", evaluate: (code) => ({ lens: "correctness", score: code.includes("return") ? 1.0 : 0.0, feedback: "checked return", pass: true }) }] }); evaluate code with "return" keyword; correctness score === 1.0

## S10: Performance lens detects nested loops
- Code with `for(let i=0;i<n;i++){for(let j=0;j<n;j++){}}`. Performance lens score < 1.0; feedback mentions performance concerns.

## S11: Composability lens rewards exports and types
- Code with `export interface Foo {}; export function bar(): Foo { return {} }`. Composability score >= 0.75.

## S12: Member agent failure fallback
- Custom evaluator that throws Error("agent crashed"). That lens falls back to score 0 with feedback mentioning the failure. Other lenses still produce valid scores.

## S13: Style lens checks for comments and type annotations
- Code with no comments, no types, no exports. Style score < 0.5. Code with all three: style score >= 0.75.

## S14: Single-member council
- council({ members: [{ lens: "correctness", weight: 1 }] }); r.scores.length === 1; r.aggregate === r.scores[0].score

## S15: Completeness lens -- short code for complex spec
- Spec with 200 words, code with 3 lines. Completeness score low. Spec with 10 words, code with 50 lines. Completeness score high.
