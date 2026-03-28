---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: init
---

# Open — L1 Copywriting Primitive

## Primitive
The operation of beginning a piece of copy in a way that establishes the reading contract, captures the reader's attention, and creates momentum into the body.

## Role
Open is the compositional act of starting. It determines whether the reader continues. The open does several things at once: it hooks attention, signals who the copy is for, establishes the voice, and creates a forward pull that carries the reader into the body of the piece. A strong open answers the reader's first unconscious question — "is this for me?" — before they've consciously asked it.

## Properties
- **Attention-demanding** — the first sentence of an open must earn the second; if it doesn't, nothing else is read
- **Contract-setting** — the open implicitly promises what the piece will deliver; the piece must deliver it
- **Reader-qualifying** — a well-crafted open attracts its right readers and repels its wrong ones

## Behavior
```
Apply(hook, reader_context) → initial_attention
Apply(desire_or_problem, initial_attention) → recognition + forward_pull
→ reader continues reading
```

## Interactions
- Composes with: `hook` — the hook is the first element of the open
- Composes with: `close` — open creates the promise; close cashes it
- Composes with: `voice` — the open establishes the voice that must hold for the whole piece

## Failure Modes
- **Slow start** — easing in with context before the hook; the reader is gone before the hook arrives
- **Wrong promise** — opening with a hook that creates a reading contract the body can't fulfill
- **Generic open** — starting with a sentence that could open any piece about any topic

## Composes Into
- `sales-letter` — the open is the critical first section
- `email-sequence` — the open determines whether each email is read
- `problem-agitate-solve` — open often begins with the problem statement

## uncode.it Analog
**init** — Open is the initialization function: it sets up state (the reader's attention and expectations), establishes the execution context (voice, tone, reading contract), and determines whether the main body executes.
