---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: wrapper
---

# Frame — L2 Storytelling Primitive

## Primitive
A structure in which an outer story contains and contextualizes an inner story; a narrative within a narrative.

## Role
Frame is the structure that allows a story to comment on itself — to ask why this story is being told, to whom, and under what circumstances. The frame story (the outer narrative) creates the context in which the inner story is received. The inner story's meaning is shaped by the frame: the same events mean differently when told by a survivor to their grandchild versus when discovered as a manuscript versus when told as testimony. Frame is also a technique for managing authorial distance: the frame narrator can comment on the inner story's events without being inside them.

## Properties
- **Two-level** — there is always an outer narrative context and an inner narrative content
- **Contextualizing** — the frame changes how the inner story is received
- **Purposive** — the frame must serve a function; pure framing without purpose adds complexity without value
- **Consistent** — the frame must be maintained; a frame that is established and then forgotten creates structural incoherence
- **Return-requiring** — a story that opens a frame must return to it

## Behavior
```
Given: a story whose meaning depends on the context of its telling
Apply: establish a framing narrative that contextualizes the inner story; embed the inner story within it; return to the frame at the close
Yield: a story whose meaning is enriched by the context of its telling — "this is a story told by X, to Y, under Z circumstances"
```

## Interactions
- Composes with: `nested`, `point-of-view`, `voice` — frame is the structural version of nested; the frame narrative has its own point-of-view; the frame narrator has a distinct voice
- Conflicts with: `frame abandonment` — establishing a frame and not returning to it

## Failure Modes
- **Forgotten frame** — the outer narrative is established and then abandoned; the audience wonders what happened to it
- **Purposeless frame** — a frame that adds complexity without changing what the inner story means
- **Frame overwhelm** — the frame story becomes more interesting than the inner story it was meant to contain
- **Frame without payoff** — the frame context never pays off; the inner story would have been the same without it

## Composes Into
- `nested` — frame is the simplest form of nested structure
- `oral-tradition` — oral storytelling frequently uses frame to establish the telling context
- `archive` — documentary and archival forms use frame to situate historical material

## uncode.it Analog
**wrapper** — Frame is narrative `wrapper`: the outer layer that provides context, metadata, and additional behavior to the inner content. Just as a wrapper function adds behavior around an inner function without changing the inner function's logic, a frame story adds context around an inner story without changing the inner story's events. The wrapper shapes how the inner content is received and interpreted.
