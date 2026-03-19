# SPEC: synthesizer

## Purpose
Trans-domain creation. Takes two unrelated domains or primitive-sets and generates novel abstractions at their intersection — not just combining A+B but producing C that didn't exist in either. Discovers hidden isomorphisms between domains and exploits structural gaps to produce genuinely new primitives.

## Composed From (Level 8)
- `observer` — cross-ecosystem pattern detection used to identify structural similarities between domains
- `discoverer` — autonomous exploration of possibility spaces within and between domains

## Composed From (Level 7)
- `registry` — access to all registered primitives and their metadata for domain representation

## Composed From (Level 6)
- `council` — evaluation criteria used to score novelty, utility, and feasibility of synthesized abstractions

## Interface (pseudocode)
```
createSynthesizer(options) -> Synthesizer

Options:
  noveltyThreshold: number             (minimum novelty score for an abstraction to be kept, default 0.5)
  maxAbstractions: number              (maximum abstractions to generate per synthesis, default 20)
  isomorphismDepth: number             (how many structural layers deep to search for similarities, default 3)
  gapWeight: number                    (0-1, importance of gap-filling vs isomorphism-extending, default 0.5)

synthesizer.addDomain(domain)          -> void
synthesizer.removeDomain(domainId)     -> boolean
synthesizer.synthesize(domainA, domainB) -> Promise<SynthesisResult>
synthesizer.abstractions()             -> Abstraction[]
synthesizer.evaluate(abstraction)      -> Promise<Evaluation>
synthesizer.on(event, handler)         -> unsubscribe
synthesizer.destroy()                  -> void

Domain:
  id: string
  name: string
  primitives: Primitive[]              (the building blocks of this domain)
  relationships: Relationship[]        (how primitives relate within this domain)
  axioms: string[]                     (foundational assumptions of this domain)

Primitive:
  id: string
  name: string
  type: string                         (e.g. 'function', 'structure', 'process', 'constraint')
  properties: Record<string, any>

Relationship:
  from: string                         (primitive id)
  to: string                           (primitive id)
  type: 'composes' | 'extends' | 'constrains' | 'transforms' | 'depends'

SynthesisResult:
  domainA: string                      (domain id)
  domainB: string                      (domain id)
  isomorphisms: Isomorphism[]          (structural similarities found)
  gaps: Gap[]                          (concepts present in one domain but absent in the other)
  abstractions: Abstraction[]          (novel abstractions generated)
  duration: number                     (ms)

Isomorphism:
  mappings: { a: string, b: string }[] (primitive id pairs that correspond structurally)
  strength: number                     (0-1, how deep the structural similarity runs)
  description: string

Gap:
  domain: string                       (the domain that HAS the concept)
  primitive: string                    (the primitive id that has no counterpart)
  potential: number                    (0-1, estimated value of filling this gap in the other domain)

Abstraction:
  id: string
  name: string
  description: string
  sourceIsomorphism: string | null     (isomorphism that inspired it, if any)
  sourceGap: string | null             (gap that inspired it, if any)
  spec: string                         (generated specification for this abstraction)
  novelty: number                      (0-1, distance from existing primitives)
  utility: number                      (0-1, estimated usefulness)
  feasibility: number                  (0-1, how implementable)

Evaluation:
  abstraction: string                  (abstraction id)
  novelty: number                      (0-1)
  utility: number                      (0-1)
  feasibility: number                  (0-1)
  composite: number                    (weighted combination)
  reasoning: string                    (explanation of scores)

Events:
  'domain:added'                       (new domain registered)
  'domain:removed'                     (domain unregistered)
  'synthesis:started'                  (synthesis run begun)
  'synthesis:complete'                 (synthesis run finished)
  'abstraction:discovered'             (new abstraction generated during synthesis)
  'abstraction:evaluated'              (abstraction scored)
```

## Behavior
- addDomain() registers a domain for synthesis; throws if domain is null/undefined or missing id/name
- addDomain() with a domain whose id already exists overwrites the previous domain
- removeDomain() removes a domain by id; returns true if it existed, false otherwise
- removeDomain() throws if any in-progress synthesis references the domain being removed
- synthesize() requires exactly two registered domain ids; throws if either is not found
- synthesize() first identifies isomorphisms by comparing structural shapes of the two domains' primitive graphs up to isomorphismDepth layers
- Isomorphism detection compares relationship types, arity, and nesting depth — not names or surface features
- After isomorphism detection, synthesize() identifies gaps: primitives in one domain with no structural counterpart in the other
- For each isomorphism with strength >= 0.3, the synthesizer generates candidate abstractions that generalize the shared structure
- For each gap with potential >= 0.4, the synthesizer generates candidate abstractions that transplant the concept to the other domain
- Generated abstractions are scored for novelty by measuring their distance from all existing primitives in both domains; abstractions below noveltyThreshold are discarded
- synthesize() returns at most maxAbstractions results, sorted by novelty descending
- abstractions() returns all abstractions discovered across all synthesis runs, sorted by composite score (novelty * 0.4 + utility * 0.35 + feasibility * 0.25) descending
- evaluate() scores a single abstraction using the L6 council evaluation pipeline; updates the abstraction's scores in place
- evaluate() throws if the abstraction id is not found
- destroy() halts any in-progress synthesis, clears all domains and abstractions, and removes all event listeners
- destroy() on an already-destroyed synthesizer throws
- Events are emitted synchronously within the operation that triggers them
- on() returns an unsubscribe function; calling it prevents future handler invocations
- 'abstraction:discovered' fires once per abstraction during synthesis, before filtering by noveltyThreshold
- 'synthesis:complete' fires after filtering, with the final SynthesisResult
