---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: program
---

# Sales Letter — L4 Copywriting Primitive

## Primitive
The complete long-form persuasion document that takes the reader from attention through desire to conversion in a single, continuous piece.

## Role
The sales letter is the mother format of direct-response copywriting. Every other copy format is a compression or adaptation of the sales letter. It is complete: it handles attention, interest, desire, proof, objections, urgency, and action in one unbroken argument. In the digital era, the sales letter lives as the long-form landing page. Its defining characteristic is length in service of persuasion — it is as long as it needs to be to answer every question, dissolve every objection, and build sufficient desire for conversion.

## Properties
- **Complete** — every persuasion element is present: hook, claim, proof, objection, urgency, cta
- **Sequential** — the elements appear in the order that matches the reader's psychological journey
- **Length-adaptive** — the length is determined by the complexity of the offer and the strength of friction, not by an arbitrary target

## Behavior
```
open(hook + headline)
→ desire activation
→ claim + proof
→ objection handling
→ urgency/scarcity
→ cta + guarantee
→ post-cta support (FAQ, P.S.)
```

## Interactions
- Composes with: `aida` — AIDA is the spine of the sales letter
- Composes with: `proof` — proof sections are essential to long-form sales letters
- Composes with: `objection` — dedicated objection sections appear before the close

## Failure Modes
- **Too short** — cutting the sales letter before it has built sufficient persuasion
- **Proof-poor** — long copy without enough social proof; length without credibility
- **Buried cta** — making the reader hunt for the action

## Composes Into
- `long-form-sales` — the fully specified version of this pattern
- `conversion-funnel` — the sales letter is often the conversion page in a funnel

## uncode.it Analog
**program** — The sales letter is a complete program: it takes the reader as input, processes them through a series of operations (hook, claim, proof, cta), and returns a binary output (converted or not). Every function in the program has a specific role; removing any of them produces errors.
